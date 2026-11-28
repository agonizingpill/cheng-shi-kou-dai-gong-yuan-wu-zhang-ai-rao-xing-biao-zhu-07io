from sqlalchemy import select

from core.queueing import result
from core.records import find, get, insert, need, scan, update
from domain.detours_model import detours
from domain.entrances_model import entrances
from domain.walk_profiles_model import walk_profiles
from domain.waiver_model import waiver_grants, waiver_deductions
from domain import waivers

# 状态：签注前「待地图签注」，签注后「地图已签注」，坡道不可用「仅告知受阻」。
# 提报时 FOR UPDATE 锁住该偏好卡的核准额度行，两人同时提报会串行扣减，不会超支。
# 任一校验或扣减失败则整笔回滚，线路单不落库，额度不扣。


def submit_detour(conn, user, data):
    existing = next(iter(find(conn, detours, code=data.code)), None)
    if existing is not None:
        # 断网重试同一提报编号：核对内容后返回原回执（提报时状态恒为待地图签注），不再扣额度。
        need(existing['entrance'] == data.entrance and existing['walk_m'] == data.walk_m,
             '该提报编号已用于另一条线路')
        return accepted(conn, existing, state='待地图签注')

    run = result(user, data.token)
    profile = run['input']['profile']
    entrance = get(conn, entrances, data.entrance, lock=True)
    candidate = next((item for item in run['result']['ranked'] if item['entry'] == data.entrance), None)
    need(candidate and entrance['park'] == profile['park'], '入口不属于这张偏好卡')
    need(entrance['ramp'] and entrance['condition'] == '现场见证', '坡道走不通，驳回提报')
    need(1 <= data.walk_m <= 3000, '步测长度超出地图标注范围')
    score = candidate['score']

    waived, weight, grant_code = [], 0, ''
    if score + 1e-9 < profile['minimum']:
        grant_row = lock_grant(conn, profile['code'])
        need(grant_row is not None, '障碍组合匹配分不足，且该偏好卡没有免扣核准')
        chosen = waivers.plan(grant_row['approved'], profile['weights'], score, profile['minimum'],
                              grant_row['quota'], grant_row['used'], entrance['tags'])
        need(chosen is not None, '障碍组合匹配分不足，免扣额度不足或无可免核准项')
        waived, weight = chosen['waived'], chosen['weight']
        grant_code = grant_row['code']
        used_after = round(grant_row['used'] + weight, 6)
        update(conn, waiver_grants, grant_code, used=used_after)
        insert(conn, waiver_deductions, code=data.code, detour=data.code,
               grant_code=grant_code, waived=waived, weight=weight, used_after=used_after, state='占用')

    insert(conn, detours, code=data.code, profile=profile['code'], entrance=data.entrance,
           walk_m=data.walk_m, score=score, state='待地图签注')
    return accepted(conn, get(conn, detours, data.code))


def lock_grant(conn, profile_code):
    row = conn.execute(
        select(waiver_grants).where(waiver_grants.c.profile == profile_code,
                                    waiver_grants.c.state == '生效').with_for_update()
    ).mappings().first()
    return dict(row) if row else None


def list_detours(conn):
    """线路单列表，附上免扣核准项与已用额度，页面可直接查看。"""
    rows = scan(conn, detours)
    grants = {row['code']: row for row in scan(conn, waiver_grants)}
    active = {row['profile']: row for row in grants.values() if row['state'] == '生效'}
    deductions = {row['detour']: row for row in scan(conn, waiver_deductions)}
    for row in rows:
        deduction = deductions.get(row['code'])
        # 有扣减的线路按当时的核准单显示，历史线路撤销核准后也能看到原额度。
        grant_row = grants.get(deduction['grant_code']) if deduction else active.get(row['profile'])
        row['waived'] = deduction['waived'] if deduction else []
        row['waived_weight'] = deduction['weight'] if deduction else 0
        row['grant'] = grant_row['code'] if grant_row else ''
        row['quota_used'] = grant_row['used'] if grant_row else 0
        row['quota_limit'] = grant_row['quota'] if grant_row else 0
    return rows


def accepted(conn, route, state=None):
    deduction = next(iter(find(conn, waiver_deductions, detour=route['code'])), None)
    return {
        'code': route['code'],
        'state': route['state'] if state is None else state,
        'score': route['score'],
        'grant': deduction['grant_code'] if deduction else '',
        'waived': deduction['waived'] if deduction else [],
        'waived_weight': deduction['weight'] if deduction else 0,
        'used_after': deduction['used_after'] if deduction else 0,
    }


def withdraw_detour(conn, user, data):
    route = get(conn, detours, data.detour, lock=True)
    if route['state'].startswith('退回'):
        need(route['state'] == '退回 ' + data.reason, '该线路已退回')
        # 断网重试同一次撤单：返回原回执，不重复退回。
        deduction = next(iter(find(conn, waiver_deductions, detour=data.detour)), None)
        return {**accepted(conn, route), 'refunded': deduction['weight'] if deduction else 0}
    need(route['state'] == '待地图签注', '已签注线路须另建改版单，额度不退')
    deduction = next(iter(find(conn, waiver_deductions, detour=data.detour, state='占用')), None)
    if deduction is not None:
        # 先锁额度行再回退，和提报扣减共用同一把行锁，避免并发撤单与提报互相覆盖。
        grant_row = get(conn, waiver_grants, deduction['grant_code'], lock=True)
        update(conn, waiver_grants, grant_row['code'],
               used=max(0, round(grant_row['used'] - deduction['weight'], 6)))
        update(conn, waiver_deductions, deduction['code'], state='已退回')
    route = update(conn, detours, data.detour, state='退回 ' + data.reason)
    return {**accepted(conn, route), 'refunded': deduction['weight'] if deduction else 0}


def explain(conn, data):
    route = get(conn, detours, data.detour)
    deduction = next(iter(find(conn, waiver_deductions, detour=data.detour)), None)
    profile = get(conn, walk_profiles, route['profile'])
    if deduction is not None:
        grant_row = get(conn, waiver_grants, deduction['grant_code'])
    else:
        grant_row = next(iter(find(conn, waiver_grants, profile=route['profile'], state='生效')), None)
    return {
        'code': route['code'],
        'profile': route['profile'],
        'entrance': route['entrance'],
        'score': route['score'],
        'minimum': profile['minimum'],
        'waived': deduction['waived'] if deduction else [],
        'waived_weight': deduction['weight'] if deduction else 0,
        'grant': grant_row['code'] if grant_row else '',
        'limit': grant_row['quota'] if grant_row else 0,
        'used': grant_row['used'] if grant_row else 0,
        'state': route['state'],
    }
