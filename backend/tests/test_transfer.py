from uuid import uuid4
import pytest
from sqlalchemy import create_engine, select, text, func
from sqlalchemy.exc import IntegrityError
from app.db import Base, engine
from app.models import User, Group, Expense, Share, Item
from app.transfer import transfer

@pytest.mark.skipif(engine.dialect.name != 'postgresql', reason='PostgreSQL data-transfer integration')
def test_transfer_rolls_back_preserves_records_and_refuses_overwrite(household):
    c,g,users=household
    header,aid=users[0];_,bid=users[1]
    base=f'/api/groups/{g["id"]}'
    c.post(base+'/items',headers=header,json={'name':'Transfer test rice'})
    c.post(base+'/expenses',headers=header,json={'title':'Transfer dinner','amount':60000,'payer_id':aid,'participants':[aid,bid]})
    schema='transfer_test_'+uuid4().hex
    with engine.begin() as connection:
        connection.execute(text('CREATE SCHEMA "'+schema+'"'))
        version=connection.scalar(text('SELECT version_num FROM alembic_version'))
    target=create_engine(engine.url.update_query_dict({'options':'-csearch_path='+schema}))
    try:
        Base.metadata.create_all(target)
        with target.begin() as connection:
            connection.execute(text('CREATE TABLE alembic_version (version_num VARCHAR(32) PRIMARY KEY)'))
            connection.execute(text('INSERT INTO alembic_version VALUES (:version)'),{'version':version})
            connection.execute(text('ALTER TABLE shares ADD CONSTRAINT fail_transfer CHECK (amount < 0)'))
        with pytest.raises(IntegrityError):
            transfer(engine,target)
        with target.begin() as connection:
            assert connection.scalar(select(func.count()).select_from(Expense))==0
            assert connection.scalar(select(func.count()).select_from(User))==0
            connection.execute(text('ALTER TABLE shares DROP CONSTRAINT fail_transfer'))
        counts=transfer(engine,target)
        assert counts['users']==3 and counts['memberships']==2 and counts['expenses']==1
        with engine.connect() as source,target.begin() as destination:
            assert destination.scalar(select(Group.join_code))==g['join_code']
            assert destination.scalar(select(User.password_hash).where(User.id==aid))==source.scalar(select(User.password_hash).where(User.id==aid))
            assert destination.scalar(select(Item.name))=='Transfer test rice'
            assert sorted(destination.execute(select(Share.amount)).scalars())==[30000,30000]
        with pytest.raises(ValueError,match='Target contains'):
            transfer(engine,target)
        with target.begin() as destination:
            new_id=destination.execute(User.__table__.insert().values(name='New user',username='after_copy',password_hash='fictional-placeholder').returning(User.id)).scalar_one()
            assert new_id>max(uid for _,uid in users)
    finally:
        target.dispose()
        with engine.begin() as connection:
            connection.execute(text('DROP SCHEMA "'+schema+'" CASCADE'))
