"""免扣组合选配。

复核员按偏好卡批出「核准项」和额度。提报时只免入口实际命中的核准项；
每一项要么全额免掉、要么不免，不能只免其中一部分。在所有能让分数过原门槛的组合里，
挑免掉权重最小的一组，也就是占用额度最少的一组。
"""


def plan(approved, weights, score, minimum, limit, used, tags):
    """返回最省额度且能过原门槛的免扣组合；无可行组合时返回 None。

    approved: 复核员核准可免的标记；weights: 偏好卡权重；
    score: 原匹配分；minimum: 原门槛；limit / used: 额度上限与已占用；
    tags: 入口实际命中的标记。
    """
    total = sum(weights.values())
    if total <= 0:
        return None
    hit = sorted({label for label in approved if label in tags})
    if not hit:
        return None
    # 每免掉权重 w，匹配分抬高 w/total；要过门槛至少补回 gap*total。
    needed = max(0.0, minimum - score) * total
    best = None
    for mask in range(1, 1 << len(hit)):
        chosen = [label for bit, label in enumerate(hit) if mask >> bit & 1]
        freed = sum(weights[label] for label in chosen)
        if freed + 1e-9 < needed or used + freed > limit + 1e-9:
            continue
        effective = round(min(1.0, score + freed / total), 4)
        candidate = (freed, len(chosen), chosen, effective)
        if best is None or candidate[:3] < best[:3]:
            best = candidate
    if best is None:
        return None
    freed, _, chosen, effective = best
    return {'waived': chosen, 'weight': round(freed, 6), 'score': effective}
