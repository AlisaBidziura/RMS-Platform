from models import Robot, Task


def robot_to_dict(robot: Robot) -> dict:
    return {
        "id": robot.id,
        "name": robot.name,
        "type": robot.type,
        "model": robot.model,
        "battery": robot.battery,
        "status": robot.status,
        "floor": robot.floor,
        "task": robot.task,
    }


def robot_to_realtime_dict(robot: Robot) -> dict:
    data = robot_to_dict(robot)
    data["x"] = robot.x
    data["y"] = robot.y
    return data


def task_to_dict(task: Task) -> dict:
    return {
        "id": task.id,
        "title": task.title,
        "kind": task.kind,
        "robotId": task.robot_id,
        "zone": task.zone,
        "status": task.status,
        "priority": task.priority,
        "time": task.time,
    }