from core.records import find, get, insert, need, scan, update
from domain.walk_profiles_model import walk_profiles
from domain.waiver_model import waiver_grants, waiver_deductions


def grant(conn, user, data):
    """复核员按偏好卡批出免扣核准项和额度；同一编号重试返回原回执。"""
    profile = get(conn, walk_profiles, data.profile, lock=True)
    existing = next(iter(find(conn, waiver_grants, code=data.code)), None)
    if existing is not None:
        need(existing['profile'] == data.profile and existing['approved'] == _labels(data.approved)
             and existing['quota'] == data.limit, '该核准编号已用于另一张偏好卡')
        return receipt(existing)
    labels = _labels(data.approved)
    need(labels and len(labels) == len(set(labels)), '核准项须为不重复的非空标记')
    need(set(labels) <= set(profile['avoid']), '核准项须是偏好卡里的应规避标记')
    need(data.limit >= 0, '额度不能为负')
    live = [row for row in find(conn, waiver_grants, profile=data.profile) if row['state'] == '生效']
    need(not live, '该偏好卡已有免扣核准')
    row = insert(conn, waiver_grants, code=data.code, profile=data.profile, approved=labels,
                 quota=data.limit, used=0, reviewer=user['sub'], state='生效')
    return receipt(row)


def revoke(conn, user, data):
    """复核员撤销核准：仍有未结占用时不可撤销；重复撤销返回原回执。"""
    grant_row = get(conn, waiver_grants, data.quota, lock=True)
    if grant_row['state'] == '已撤销':
        return {'code': grant_row['code'], 'state': '已撤销'}
    need(not find(conn, waiver_deductions, grant_code=grant_row['code'], state='占用'),
         '额度仍有占用，须先撤单')
    update(conn, waiver_grants, grant_row['code'], state='已撤销')
    return {'code': grant_row['code'], 'state': '已撤销'}


def live(conn, profile_code):
    """当前生效的核准；撤销后不再参与提报。"""
    return next((row for row in find(conn, waiver_grants, profile=profile_code, state='生效')), None)


def list_grants(conn):
    return scan(conn, waiver_grants)


def _labels(approved):
    return [x for x in approved if isinstance(x, str) and x]


def receipt(row):
    return {'code': row['code'], 'profile': row['profile'], 'approved': row['approved'],
            'limit': row['quota'], 'used': row['used'], 'state': row['state']}
