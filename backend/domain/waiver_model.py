from sqlalchemy import CheckConstraint, Column, Float, ForeignKey, Integer, JSON, String, Table

from core.db import metadata


# 复核员按偏好卡批出的免扣核准项和额度。used 按已免掉的权重累计。
# state 为「生效」或「已撤销」；撤销保留原记录，便于重试时返回原回执。
waiver_grants = Table('waiver_grants', metadata,
    Column('code', String(64), primary_key=True),
    Column('profile', String(160), ForeignKey('walk_profiles.code'), nullable=False),
    Column('approved', JSON, nullable=False),
    Column('quota', Float, nullable=False),
    Column('used', Float, nullable=False),
    Column('reviewer', String(160), nullable=False),
    Column('state', String(160), nullable=False),
    CheckConstraint('quota >= 0'),
    CheckConstraint('used >= 0'),
)

# 提报成功时从额度实际扣减的预约。签注前撤单按原扣减退回，签注后不退。
# used_after 记录扣减后的已用额度，供提报回执与断网重试原样返回。
waiver_deductions = Table('waiver_deductions', metadata,
    Column('code', String(64), primary_key=True),
    Column('detour', String(160), ForeignKey('detours.code'), nullable=False, unique=True),
    Column('grant_code', String(160), ForeignKey('waiver_grants.code'), nullable=False),
    Column('waived', JSON, nullable=False),
    Column('weight', Float, nullable=False),
    Column('used_after', Float, nullable=False),
    Column('state', String(160), nullable=False),
    CheckConstraint('weight >= 0'),
)
