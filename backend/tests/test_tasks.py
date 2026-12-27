import pytest
import asyncio
from models import Robot, Task
from sqlalchemy import func, select
async def test_create_task(client, admin_headers, db_session, admin_user):
    robot = Robot(id='robot_01', name='Test Robot', type='cleaner', model='Autoxing X1', battery=100, status='available', floor=1)
    db_session.add(robot)
    await db_session.commit()
    payload = {'title': 'Test task', 'kind': 'cleaning', 'robotId': 'robot_01', 'zone': 'Floor 1'}
    response = await client.post('/api/tasks', json=payload, headers=admin_headers)
    assert response.status_code == 201
    data = response.json()
    assert data['title'] == 'Test task'
    assert data['kind'] == 'cleaning'
    assert data['robotId'] == 'robot_01'
    assert data['zone'] == 'Floor 1'
    assert data['id']
    assert data['priority'] == 'Обычный'
    assert data['status'] == 'Ожидает'
    assert data['time']
    _id = data['id']
    db_data = await db_session.get(Task, _id)
    assert db_data is not None
    assert db_data.id == data['id']
    assert db_data.title == data['title']
    assert db_data.kind == data['kind']
    assert db_data.robot_id == data['robotId']
    assert db_data.zone == data['zone']
    assert db_data.author_id == admin_user.id
    assert db_data.status == data['status']
    assert db_data.priority == 'Обычный'
    assert db_data.time
async def test_create_task_robot_not_found(client, admin_headers):
    payload = {'title': 'Test task', 'kind': 'cleaning', 'robotId': 'robot_123', 'zone': 'Floor 1'}
    response = await client.post('/api/tasks', json=payload, headers=admin_headers)
    assert response.status_code == 404
    assert response.json()['detail'] == 'Робот не найден'
async def test_create_task_robot_unavailable(client, admin_headers, db_session):
    robot = Robot(id='robot_01', name='Test Robot', type='cleaner', model='Autoxing X1', battery=100, status='working', floor=1)
    db_session.add(robot)
    await db_session.commit()
    payload = {'title': 'Test task', 'kind': 'cleaning', 'robotId': 'robot_01', 'zone': 'Floor 1'}
    response = await client.post('/api/tasks', json=payload, headers=admin_headers)
    assert response.status_code == 409
    assert response.json()['detail'] == 'Робот сейчас недоступен для новой задачи'
@pytest.mark.parametrize(
    "task_status",
    ["Ожидает", "В работе", "Требует внимания"]
)
async def test_create_task_robot_has_active_task(client, admin_headers, db_session, admin_user, task_status):
    robot = Robot(id='robot_01', name='Test Robot', type='cleaner', model='Autoxing X1', battery=100, status='available', floor=1)
    task = Task(id='T-001', title='Existing task', kind='cleaning', robot_id='robot_01',
                zone='Floor 1', status=task_status, priority='Обычный', time='12:00', author_id=admin_user.id)
    db_session.add(robot)
    db_session.add(task)
    await db_session.commit()
    payload = {'title': 'Test task', 'kind': 'cleaning', 'robotId': 'robot_01', 'zone': 'Floor 1'}
    response = await client.post('/api/tasks', json=payload, headers=admin_headers)
    assert response.status_code == 409
    assert response.json()['detail'] == 'У робота уже есть активная задача'
    res = await db_session.scalar(select(func.count()).select_from(Task))
    assert res == 1
async def test_create_task_blank_title(client, admin_headers, db_session):
    robot = Robot(id='robot_01', name='Test Robot', type='cleaner', model='Autoxing X1', battery=100, status='available', floor=1)
    db_session.add(robot)
    await db_session.commit()
    payload = {'title': '   ', 'kind': 'cleaning', 'robotId': 'robot_01', 'zone': 'Floor 1'}
    response = await client.post('/api/tasks', json=payload, headers=admin_headers)
    assert response.status_code == 422

@pytest.mark.parametrize(
    'field',
    ['kind', 'robotId', 'zone'],
)
async def test_create_task_blank_other_fields(client, admin_headers, db_session, field):
    robot = Robot(id='robot_01', name='Test Robot', type='cleaner', model='Autoxing X1', battery=100, status='available', floor=1)
    db_session.add(robot)
    await db_session.commit()
    payload = {
        'title': 'Test task',
        'kind': 'cleaning',
        'robotId': 'robot_01',
        'zone': 'Floor 1',
    }
    payload[field] = '   '
    response = await client.post(
        '/api/tasks',
        json=payload,
        headers=admin_headers,
    )
    assert response.status_code == 422
async def test_create_task_high_priority(client, admin_headers, db_session):
    robot = Robot(id='robot_01', name='Test Robot', type='cleaner', model='Autoxing X1', battery=100, status='available', floor=1)
    db_session.add(robot)
    await db_session.commit()
    payload = {'title': 'Test task', 'kind': 'cleaning', 'robotId': 'robot_01', 'zone': 'Floor 1', 'priority': 'Высокий'}
    response = await client.post('/api/tasks', json=payload, headers=admin_headers)
    assert response.status_code == 201
    assert response.json()['priority'] == "Высокий"
    created_task = await db_session.get(Task, response.json()['id'])
    assert created_task is not None
    assert created_task.priority == "Высокий"


async def test_create_task_invalid_priority(client, admin_headers, db_session):
    robot = Robot(id='robot_01', name='Test Robot', type='cleaner', model='Autoxing X1', battery=100, status='available', floor=1)
    db_session.add(robot)
    await db_session.commit()
    payload = {
        'title': 'Test task',
        'kind': 'cleaning',
        'robotId': 'robot_01',
        'zone': 'Floor 1',
        'priority': 'Срочный',
    }
    response = await client.post(
        '/api/tasks',
        json=payload,
        headers=admin_headers,
    )
    assert response.status_code == 422
async def test_create_task_without_title(client, admin_headers, db_session):
    robot = Robot(
        id='robot_01',
        name='Test Robot',
        type='cleaner',
        model='Autoxing X1',
        battery=100,
        status='available',
        floor=1,
    )
    db_session.add(robot)
    await db_session.commit()
    payload = {
        'kind': 'cleaning',
        'robotId': 'robot_01',
        'zone': 'Floor 1'
    }
    response = await client.post(
        '/api/tasks',
        json=payload,
        headers=admin_headers
    )
    assert response.status_code == 422
async def test_create_task_title_too_long(client, admin_headers, db_session):
    robot = Robot(
        id='robot_01',
        name='Test Robot',
        type='cleaner',
        model='Autoxing X1',
        battery=100,
        status='available',
        floor=1,
    )
    db_session.add(robot)
    await db_session.commit()
    payload = {
        'title': 'a' * 256,
        'kind': 'cleaning',
        'robotId': 'robot_01',
        'zone': 'Floor 1'
    }
    response = await client.post(
        '/api/tasks',
        json=payload,
        headers=admin_headers
    )
    assert response.status_code == 422
@pytest.mark.parametrize(
    'headers, expected_detail',
    [
        ({}, 'Требуется авторизация'),
        ({'Authorization': 'Bearer wrong-token'}, 'Недействительный или просроченный токен'),
    ],
    ids=['without_token', 'wrong_token']
)
async def test_create_task_invalid_auth(client, db_session, headers, expected_detail):
    payload = {
        'title': 'Test task',
        'kind': 'cleaning',
        'robotId': 'robot_01',
        'zone': 'Floor 1'
    }
    response = await client.post(
        '/api/tasks',
        json=payload,
        headers=headers
    )
    assert response.status_code == 401
    assert response.headers['WWW-Authenticate'] == 'Bearer'
    assert response.json()['detail'] == expected_detail
    assert await db_session.scalar(select(func.count()).select_from(Task)) == 0
async def test_cancel_running_task(client, admin_headers, db_session, admin_user):
    robot = Robot(id='robot_01', name='Test Robot', type='cleaner', model='Autoxing X1', battery=100, status='working', floor=1, task='Existing task')
    task = Task(id='T-001', title='Existing task', kind='cleaning', robot_id='robot_01',
                zone='Floor 1', status='В работе', priority='Обычный', time='12:00', author_id=admin_user.id)
    db_session.add(robot)
    db_session.add(task)
    await db_session.commit()
    response = await client.patch('/api/tasks/T-001', json={'status': 'Отменена'}, headers=admin_headers)
    assert response.status_code == 200
    await db_session.refresh(robot)
    await db_session.refresh(task)
    assert robot.task is None
    assert robot.status == 'available'
    assert task.status == 'Отменена'
async def test_complete_running_task(client, admin_headers, db_session, admin_user):
    robot = Robot(id='robot_01', name='Test Robot', type='cleaner', model='Autoxing X1', battery=100, status='working', floor=1, task='Existing task')
    task = Task(id='T-001', title='Existing task', kind='cleaning', robot_id='robot_01',
                zone='Floor 1', status='В работе', priority='Обычный', time='12:00', author_id=admin_user.id)
    db_session.add(robot)
    db_session.add(task)
    await db_session.commit()
    response = await client.patch('/api/tasks/T-001', json={'status': 'Завершена'}, headers=admin_headers)
    assert response.status_code == 200
    await db_session.refresh(robot)
    await db_session.refresh(task)
    assert robot.task is None
    assert task.status == 'Завершена'
    assert robot.status == 'available'
async def test_start_task_robot_unavailable(client, admin_headers, db_session, admin_user):
    robot = Robot(
        id='robot_01', name='Test Robot', type='cleaner', model='Autoxing X1',
        battery=100, status='offline', floor=1,
    )
    task = Task(id='T-001', title='Existing task', kind='cleaning', robot_id='robot_01',
                zone='Floor 1', status='Ожидает', priority='Обычный', time='12:00', author_id=admin_user.id)
    db_session.add(robot)
    db_session.add(task)
    await db_session.commit()
    response = await client.patch('/api/tasks/T-001', json={'status': 'В работе'}, headers=admin_headers)
    assert response.status_code == 409
    assert response.json()['detail'] == 'Робот недоступен'
    await db_session.refresh(task)
    await db_session.refresh(robot)
    assert task.status == 'Ожидает'
    assert robot.status == 'offline'
    assert robot.task is None
@pytest.mark.parametrize('terminal_status', ['Завершена', 'Отменена'])
async def test_terminal_task_cannot_change_status(client, admin_headers, db_session, admin_user, terminal_status):
    robot = Robot(id='robot_01', name='Test Robot', type='cleaner', model='Autoxing X1', battery=100, status='available', floor=1)
    task = Task(
        id='T-001', title='Existing task', kind='cleaning', robot_id='robot_01',
        zone='Floor 1', status=terminal_status, priority='Обычный', time='12:00', author_id=admin_user.id,
    )
    db_session.add(robot)
    db_session.add(task)
    await db_session.commit()

    response = await client.patch(
        '/api/tasks/T-001',
        json={'status': 'Ожидает'},
        headers=admin_headers,
    )

    assert response.status_code == 400
    await db_session.refresh(task)
    assert task.status == terminal_status


async def test_cancel_task_idempotent(client, admin_headers, db_session, admin_user):
    robot = Robot(id='robot_01', name='Test Robot', type='cleaner', model='Autoxing X1', battery=100, status='working',
                  floor=1, task='Existing task')
    task = Task(id='T-001', title='Existing task', kind='cleaning', robot_id='robot_01',
                zone='Floor 1', status='В работе', priority='Обычный', time='12:00', author_id=admin_user.id)
    db_session.add(robot)
    db_session.add(task)
    await db_session.commit()
    response1 = await client.patch('/api/tasks/T-001', json={'status': 'Отменена'}, headers=admin_headers)
    await db_session.refresh(task)
    await db_session.refresh(robot)
    assert response1.status_code == 200
    response2 = await client.patch('/api/tasks/T-001', json={'status': 'Отменена'}, headers=admin_headers)
    await db_session.refresh(task)
    assert response2.status_code == 200
    assert task.status == 'Отменена'
    assert robot.status == 'available'
    assert robot.task is None
@pytest.mark.concurrency
async def test_concurrent_task_creation(client, admin_headers, db_session):
    robot = Robot(id='robot_01', name='Test Robot', type='cleaner', model='Autoxing X1', battery=100, status='available', floor=1)
    db_session.add(robot)
    await db_session.commit()
    payload_a = {
        'title': 'Task A',
        'kind': 'cleaning',
        'robotId': 'robot_01',
        'zone': 'Floor 1'
    }

    payload_b = {
        'title': 'Task B',
        'kind': 'delivery',
        'robotId': 'robot_01',
        'zone': 'Floor 2'
    }
    responses = await asyncio.gather(
        client.post('/api/tasks', json=payload_a, headers=admin_headers),
        client.post('/api/tasks', json=payload_b, headers=admin_headers)
    )
    statuses = sorted(response.status_code for response in responses)
    task_ids = (await db_session.scalars(
        select(Task.id).where(Task.robot_id == robot.id).order_by(Task.id)
    )).all()
    assert statuses == [201, 409], f'Сохранённые задачи: {task_ids}'
    created_task_id = next(response.json()['id'] for response in responses if response.status_code == 201)
    assert task_ids == [created_task_id]
