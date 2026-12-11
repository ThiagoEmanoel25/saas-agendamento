import os
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['JWT_SECRET_KEY'] = 'test-only-secret-key-with-at-least-32-bytes'

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi_app.main import app
from fastapi_app.db import Base, get_db
from fastapi_app import models
from fastapi_app.auth import create_access_token

@pytest.fixture
def setup():
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    session.add_all([models.Tenant(id=i,name=f'Clinic {i}',subdomain=f'clinic{i}') for i in (1,2)])
    session.flush()
    for id,tenant,role in [(1,1,'patient'),(2,1,'doctor'),(3,2,'admin'),(4,2,'doctor')]:
        session.add(models.User(id=id,tenant_id=tenant,role=role,name=str(id),email=f'{id}@test.com',password_hash='unused'))
    session.commit()
    app.dependency_overrides[get_db] = lambda: session
    with TestClient(app) as client:
        yield client, session
    app.dependency_overrides.clear()
    session.close()
    engine.dispose()

def headers(id):
    return {'Authorization': 'Bearer '+create_access_token(id)}

def payload(**changes):
    data=dict(doctor_id=2,tenant_id=1,appointment_date='2027-01-05T00:00:00',start_time='09:00',end_time='10:00')
    return data | changes

def test_appointment_and_conflict(setup):
    client,_=setup
    assert client.post('/appointments/',json=payload(),headers=headers(1)).status_code==201
    assert client.post('/appointments/',json=payload(),headers=headers(1)).status_code==400
    assert len(client.get('/appointments/',headers=headers(1)).json())==1

@pytest.mark.parametrize('changes,code', [({'tenant_id':2},403),({'doctor_id':4},400),({'end_time':'08:00'},400),({'status':'invented'},422)])
def test_reject_invalid_appointments(setup,changes,code):
    client,_=setup
    assert client.post('/appointments/',json=payload(**changes),headers=headers(1)).status_code==code

def test_cross_tenant_admin_cannot_read_modify_cancel(setup):
    client,_=setup
    id=client.post('/appointments/',json=payload(),headers=headers(1)).json()['id']
    assert client.get(f'/appointments/{id}',headers=headers(3)).status_code==404
    assert client.patch(f'/appointments/{id}',json={'status':'canceled'},headers=headers(3)).status_code==404
    assert client.patch(f'/appointments/{id}/cancel',headers=headers(3)).status_code==404
    assert client.get('/appointments/',headers=headers(3)).json()==[]
    assert client.patch(f'/appointments/{id}',json={'tenant_id':2},headers=headers(1)).status_code==403

def test_registration_and_login(setup):
    client,_=setup
    data=dict(name='Test',email='test@example.com',password='password123',tenant_id=1)
    assert client.post('/auth/register',json=data).status_code==201
    assert client.post('/auth/login',json=data).status_code==200
    assert client.post('/auth/register',json=data|{'email':'other@example.com','tenant_id':99}).status_code==400

def test_bad_token_identity(setup):
    client,_=setup
    assert client.get('/appointments/',headers=headers('invalid')).status_code==401
    assert client.get('/appointments/').status_code==401
