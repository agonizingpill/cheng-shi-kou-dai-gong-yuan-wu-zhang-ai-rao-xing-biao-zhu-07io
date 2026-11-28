from core.queueing import submit
from core.records import find, get, insert, need, scan
from domain.entrances_model import entrances
from domain.walk_profiles_model import walk_profiles
from domain.waiver_model import waiver_grants


def draft_profile(conn, user, data):
    need(isinstance(data.avoid, list) and data.avoid and all(isinstance(x,str) and x for x in data.avoid),
         '至少提供一个有效避让标记')
    need(isinstance(data.weights, dict), '权重应为对象')
    need(set(data.weights) == set(data.avoid) and all(type(x) in (int,float) and 0 < x <= 5 for x in data.weights.values()),
         '每条应规避标记须有 0 至 5 的权重')
    need(0 <= data.minimum <= 1, '匹配分门槛必须在 0 到 1')
    need(any(row['park'] == data.park for row in scan(conn, entrances)), '公园尚未登记入口')
    return insert(conn, walk_profiles, **data.model_dump())


def match_entrances(conn, user, data):
    profile = get(conn, walk_profiles, data.profile)
    observed = [row for row in scan(conn, entrances) if row['park'] == profile['park']
                and row['condition'] == '现场见证']
    need(observed, '没有见证过的入口')
    grant_row = next(iter(find(conn, waiver_grants, profile=data.profile, state='生效')), None)
    # 计算时带上核准项与额度余额，提报复核时可对照。
    return submit(user, {
        'profile': profile,
        'entrances': observed,
        'waiver': ({'code': grant_row['code'], 'approved': grant_row['approved'],
                    'limit': grant_row['quota'], 'used': grant_row['used']} if grant_row else None),
    })
