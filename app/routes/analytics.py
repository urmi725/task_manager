from flask import Blueprint, jsonify, render_template
from flask_login import login_required, current_user
from app.models import Task
import pandas as pd
import numpy as np

analytics = Blueprint('analytics', __name__)


def get_task_dataframe(user_id: int) -> pd.DataFrame:
    """Load user's tasks into a Pandas DataFrame."""
    tasks = Task.query.filter_by(user_id=user_id).all()
    if not tasks:
        return pd.DataFrame(columns=['id', 'title', 'priority', 'status', 'created_at'])

    data = [t.to_dict() for t in tasks]
    df = pd.DataFrame(data)
    df['created_at'] = pd.to_datetime(df['created_at'])
    return df


@analytics.route('/api/analytics', methods=['GET'])
@login_required
def get_analytics():
    """Return analytics summary as JSON using Pandas & NumPy."""
    df = get_task_dataframe(current_user.id)

    if df.empty:
        return jsonify({
            'total_tasks': 0,
            'completed_tasks': 0,
            'pending_tasks': 0,
            'in_progress_tasks': 0,
            'completion_percentage': 0.0,
            'priority_breakdown': {},
            'status_breakdown': {},
            'avg_tasks_per_day': 0.0
        })

    total = int(len(df))
    completed = int((df['status'] == 'completed').sum())
    pending = int((df['status'] == 'pending').sum())
    in_progress = int((df['status'] == 'in_progress').sum())

    # NumPy for percentage calculation
    completion_pct = float(np.round((completed / total) * 100, 2)) if total > 0 else 0.0

    # Priority breakdown using pandas value_counts
    priority_breakdown = df['priority'].value_counts().to_dict()
    priority_breakdown = {k: int(v) for k, v in priority_breakdown.items()}

    # Status breakdown
    status_breakdown = df['status'].value_counts().to_dict()
    status_breakdown = {k: int(v) for k, v in status_breakdown.items()}

    # Average tasks created per day using NumPy
    if len(df) > 1:
        date_counts = df.groupby(df['created_at'].dt.date).size().values
        avg_per_day = float(np.round(np.mean(date_counts), 2))
    else:
        avg_per_day = float(total)

    return jsonify({
        'total_tasks': total,
        'completed_tasks': completed,
        'pending_tasks': pending,
        'in_progress_tasks': in_progress,
        'completion_percentage': completion_pct,
        'priority_breakdown': priority_breakdown,
        'status_breakdown': status_breakdown,
        'avg_tasks_per_day': avg_per_day
    })


@analytics.route('/analytics')
@login_required
def analytics_page():
    df = get_task_dataframe(current_user.id)

    if df.empty:
        stats = {
            'total': 0, 'completed': 0, 'pending': 0,
            'in_progress': 0, 'completion_pct': 0.0,
            'high': 0, 'medium': 0, 'low': 0
        }
    else:
        total = len(df)
        completed = int((df['status'] == 'completed').sum())
        pending = int((df['status'] == 'pending').sum())
        in_progress = int((df['status'] == 'in_progress').sum())
        completion_pct = float(np.round((completed / total) * 100, 2)) if total > 0 else 0.0

        priority_counts = df['priority'].value_counts()
        stats = {
            'total': total,
            'completed': completed,
            'pending': pending,
            'in_progress': in_progress,
            'completion_pct': completion_pct,
            'high': int(priority_counts.get('high', 0)),
            'medium': int(priority_counts.get('medium', 0)),
            'low': int(priority_counts.get('low', 0)),
        }

    return render_template('analytics.html', stats=stats)
