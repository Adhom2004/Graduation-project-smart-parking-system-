from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app import db
from app.models import User, ParkingSlot, ParkingSession, PaymentTransaction, GateLog
from app.forms import AddBalanceForm
from datetime import datetime

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.before_request
@login_required
def admin_required():
    if not current_user.is_admin:
        flash('Access denied. Admins only.', 'danger')
        return redirect(url_for('user.dashboard'))

@admin_bp.route('/')
def dashboard():
    # Statistics
    total_users = User.query.count()
    active_sessions = ParkingSession.query.filter_by(status='active').count()
    available_slots = ParkingSlot.query.filter_by(status='available').count()
    today_revenue = db.session.query(db.func.sum(PaymentTransaction.amount)).filter(
        db.func.date(PaymentTransaction.timestamp) == datetime.utcnow().date()
    ).scalar() or 0
    return render_template('admin/dashboard.html', total_users=total_users,
                           active_sessions=active_sessions, available_slots=available_slots,
                           today_revenue=today_revenue)

@admin_bp.route('/users')
def users():
    users = User.query.all()
    return render_template('admin/users.html', users=users)

@admin_bp.route('/users/toggle_admin/<int:user_id>', methods=['POST'])
def toggle_admin(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        return jsonify({'error': 'Cannot change your own admin status'}), 400
    user.is_admin = not user.is_admin
    db.session.commit()
    return jsonify({'success': True, 'is_admin': user.is_admin})

@admin_bp.route('/users/delete/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        return jsonify({'error': 'Cannot delete yourself'}), 400
    db.session.delete(user)
    db.session.commit()
    return jsonify({'success': True})

@admin_bp.route('/slots')
def slots():
    slots = ParkingSlot.query.order_by(ParkingSlot.slot_number).all()
    return render_template('admin/slots.html', slots=slots)

@admin_bp.route('/slots/add', methods=['POST'])
def add_slot():
    data = request.get_json()
    slot_number = data.get('slot_number')
    size = data.get('size')
    if not slot_number or not size:
        return jsonify({'error': 'Missing data'}), 400
    # Check if slot number exists
    if ParkingSlot.query.filter_by(slot_number=slot_number).first():
        return jsonify({'error': 'Slot number already exists'}), 400
    slot = ParkingSlot(slot_number=slot_number, size=size)
    db.session.add(slot)
    db.session.commit()
    return jsonify({'success': True, 'slot': {'id': slot.id, 'slot_number': slot.slot_number, 'size': slot.size, 'status': slot.status}})

@admin_bp.route('/slots/delete/<int:slot_id>', methods=['DELETE'])
def delete_slot(slot_id):
    slot = ParkingSlot.query.get_or_404(slot_id)
    # Ensure no active sessions
    if ParkingSession.query.filter_by(slot_id=slot_id, status='active').first():
        return jsonify({'error': 'Cannot delete slot with active session'}), 400
    db.session.delete(slot)
    db.session.commit()
    return jsonify({'success': True})

@admin_bp.route('/sessions')
def sessions():
    sessions = ParkingSession.query.order_by(ParkingSession.start_time.desc()).all()
    return render_template('admin/sessions.html', sessions=sessions)