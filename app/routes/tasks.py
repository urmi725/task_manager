from flask import Blueprint, request, jsonify, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db, socketio
from app.models import Task
from flask_socketio import emit

tasks = Blueprint('tasks', __name__)

VALID_PRIORITIES = {'low', 'medium', 'high'}
VALID_STATUSES = {'pending', 'in_progress', 'completed'}


# ── WebSocket events ────────────────────────────────────────────────────────

@socketio.on('connect')
def handle_connect():
    print(f'Client connected: {request.sid}')


@socketio.on('disconnect')
def handle_disconnect():
    print(f'Client disconnected: {request.sid}')


def broadcast_task_event(event_type: str, task: Task):
    """Broadcast a task change to all connected WebSocket clients."""
    socketio.emit('task_update', {
        'event': event_type,
        'task': task.to_dict()
    })


# ── Frontend page ────────────────────────────────────────────────────────────

@tasks.route('/dashboard')
@login_required
def dashboard():
    user_tasks = Task.query.filter_by(user_id=current_user.id).order_by(Task.created_at.desc()).all()
    return render_template('dashboard.html', tasks=user_tasks)


# ── REST API ─────────────────────────────────────────────────────────────────

@tasks.route('/api/tasks', methods=['GET'])
@login_required
def get_tasks():
    """Get all tasks for the current user."""
    status_filter = request.args.get('status')
    priority_filter = request.args.get('priority')

    query = Task.query.filter_by(user_id=current_user.id)

    if status_filter and status_filter in VALID_STATUSES:
        query = query.filter_by(status=status_filter)
    if priority_filter and priority_filter in VALID_PRIORITIES:
        query = query.filter_by(priority=priority_filter)

    user_tasks = query.order_by(Task.created_at.desc()).all()
    return jsonify({'tasks': [t.to_dict() for t in user_tasks], 'count': len(user_tasks)})


@tasks.route('/api/tasks', methods=['POST'])
@login_required
def add_task():
    """Create a new task."""
    data = request.get_json() if request.is_json else request.form

    title = (data.get('title') or '').strip()
    if not title:
        return jsonify({'error': 'Title is required.'}), 400

    priority = (data.get('priority') or 'medium').lower()
    status = (data.get('status') or 'pending').lower()

    if priority not in VALID_PRIORITIES:
        return jsonify({'error': f'Priority must be one of {sorted(VALID_PRIORITIES)}.'}), 400
    if status not in VALID_STATUSES:
        return jsonify({'error': f'Status must be one of {sorted(VALID_STATUSES)}.'}), 400

    task = Task(
        title=title,
        description=(data.get('description') or '').strip(),
        priority=priority,
        status=status,
        user_id=current_user.id
    )
    db.session.add(task)
    db.session.commit()

    broadcast_task_event('created', task)
    return jsonify({'message': 'Task created.', 'task': task.to_dict()}), 201


@tasks.route('/api/tasks/<int:task_id>', methods=['PUT'])
@login_required
def update_task(task_id):
    """Update an existing task."""
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first()
    if not task:
        return jsonify({'error': 'Task not found.'}), 404

    data = request.get_json() if request.is_json else request.form

    if 'title' in data and data['title'].strip():
        task.title = data['title'].strip()
    if 'description' in data:
        task.description = data['description'].strip()
    if 'priority' in data:
        if data['priority'].lower() not in VALID_PRIORITIES:
            return jsonify({'error': f'Priority must be one of {sorted(VALID_PRIORITIES)}.'}), 400
        task.priority = data['priority'].lower()
    if 'status' in data:
        if data['status'].lower() not in VALID_STATUSES:
            return jsonify({'error': f'Status must be one of {sorted(VALID_STATUSES)}.'}), 400
        task.status = data['status'].lower()

    db.session.commit()
    broadcast_task_event('updated', task)
    return jsonify({'message': 'Task updated.', 'task': task.to_dict()})


@tasks.route('/api/tasks/<int:task_id>', methods=['DELETE'])
@login_required
def delete_task(task_id):
    """Delete a task."""
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first()
    if not task:
        return jsonify({'error': 'Task not found.'}), 404

    task_data = task.to_dict()
    db.session.delete(task)
    db.session.commit()

    socketio.emit('task_update', {'event': 'deleted', 'task': task_data})
    return jsonify({'message': 'Task deleted.'})


# ── Form-based actions (for HTML frontend) ───────────────────────────────────

@tasks.route('/tasks/add', methods=['POST'])
@login_required
def add_task_form():
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    priority = request.form.get('priority', 'medium').lower()
    status = request.form.get('status', 'pending').lower()

    if not title:
        flash('Title is required.', 'danger')
        return redirect(url_for('tasks.dashboard'))

    task = Task(title=title, description=description, priority=priority,
                status=status, user_id=current_user.id)
    db.session.add(task)
    db.session.commit()
    broadcast_task_event('created', task)
    flash('Task added successfully!', 'success')
    return redirect(url_for('tasks.dashboard'))


@tasks.route('/tasks/delete/<int:task_id>', methods=['POST'])
@login_required
def delete_task_form(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first()
    if task:
        task_data = task.to_dict()
        db.session.delete(task)
        db.session.commit()
        socketio.emit('task_update', {'event': 'deleted', 'task': task_data})
        flash('Task deleted.', 'info')
    return redirect(url_for('tasks.dashboard'))


@tasks.route('/tasks/update/<int:task_id>', methods=['POST'])
@login_required
def update_task_form(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first()
    if task:
        task.status = request.form.get('status', task.status).lower()
        task.priority = request.form.get('priority', task.priority).lower()
        task.title = request.form.get('title', task.title).strip() or task.title
        task.description = request.form.get('description', task.description)
        db.session.commit()
        broadcast_task_event('updated', task)
        flash('Task updated.', 'success')
    return redirect(url_for('tasks.dashboard'))
