import json

from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime
from app import db
from app.models import ParkingSlot, ParkingSession, PaymentTransaction, ParkingRequest, GateLog
from app.forms import AddBalanceForm, RequestParkingForm, PaymentForm
from app.mqtt_client import mqtt_publish
from config import Config

user_bp = Blueprint('user', __name__)

@user_bp.route('/dashboard')
@login_required
def dashboard():
    # Look for a session that is EITHER 'active' OR 'payment_pending'
    active_session = ParkingSession.query.filter(
        ParkingSession.user_id == current_user.id,
        ParkingSession.status.in_(['active', 'payment_pending'])
    ).first()

    if active_session:
        # Only recalculate the running cost if the session is still strictly 'active'
        # If it is 'payment_pending', the final cost is already locked in.
        if active_session.status == 'active':
            duration = datetime.utcnow() - active_session.start_time
            hours = duration.total_seconds() / 3600
            rate = Config.SMALL_CAR_RATE if active_session.slot.size == 'small' else Config.LARGE_CAR_RATE
            estimated_cost = hours * rate
            active_session.cost = estimated_cost
            db.session.commit()
            
    return render_template('user/dashboard.html', user=current_user, active_session=active_session)
@user_bp.route('/add_balance', methods=['GET', 'POST'])
@login_required
def add_balance():
    form = AddBalanceForm()
    if form.validate_on_submit():
        amount = form.amount.data
        current_user.add_balance(amount)
        flash(f'${amount:.2f} added to your wallet.', 'success')
        return redirect(url_for('user.dashboard'))
    return render_template('user/add_balance.html', form=form)

@user_bp.route('/request_parking', methods=['GET', 'POST'])
@login_required
def request_parking():
    # 1. Check if user already has a car in the lot (active OR payment_pending)
    # Depends on ParkingSession model
    in_use_session = ParkingSession.query.filter(
        ParkingSession.user_id == current_user.id,
        ParkingSession.status.in_(['active', 'payment_pending'])
    ).first()
    
    if in_use_session:
        flash('You must complete your current parking session and payment before requesting a new one.', 'warning')
        return redirect(url_for('user.dashboard'))

    # 2. Check if user is already waiting at the gate
    # Depends on ParkingRequest model
    pending_request = ParkingRequest.query.filter_by(
        user_id=current_user.id, 
        status='pending'
    ).first()
    
    if pending_request:
        return render_template('user/waiting.html')

    # 3. Check physical capacity vs queue
    # Depends on ParkingSlot and ParkingRequest models
    available_slots_count = ParkingSlot.query.filter_by(status='available').count()
    pending_requests_count = ParkingRequest.query.filter_by(status='pending').count()

    # If the number of people waiting equals or exceeds the available slots, it's full.
    if available_slots_count <= pending_requests_count:
        flash('Sorry, the parking lot is currently full. Please try again later.', 'danger')
        return redirect(url_for('user.dashboard'))

    form = RequestParkingForm()
    if form.validate_on_submit():
        # 4. Create the request in the database
        new_request = ParkingRequest(
            user_id=current_user.id,
            status='pending' # Explicitly setting status based on your model
        )
        db.session.add(new_request)
        db.session.commit()
        
        # 5. Tell hardware to measure the vehicle
        mqtt_publish(Config.TOPIC_GATE_CMD, json.dumps({"measure": True}))
        
        return render_template('user/waiting.html')
        
    return render_template('user/request_parking.html', form=form)

@user_bp.route('/check_parking_status')
@login_required
def check_parking_status():
    active = ParkingSession.query.filter_by(user_id=current_user.id, status='active').first()
    if active:
        return jsonify({'status': 'active', 'session_id': active.id})
    pending = ParkingRequest.query.filter_by(user_id=current_user.id, status='pending').first()
    if pending:
        return jsonify({'status': 'pending'})
    return jsonify({'status': 'none'})

@user_bp.route('/leave_parking', methods=['POST'])
@login_required
def leave_parking():
    session = ParkingSession.query.filter(
        ParkingSession.user_id == current_user.id,
        ParkingSession.status.in_(['active', 'payment_pending'])
    ).first()
    if not session:
        flash('No active parking session found.', 'danger')
        return redirect(url_for('user.dashboard'))

    duration = datetime.utcnow() - session.start_time
    hours = duration.total_seconds() / 3600
    rate = Config.SMALL_CAR_RATE if session.slot.size == 'small' else Config.LARGE_CAR_RATE
    session.cost = hours * rate
    session.status = 'payment_pending'
    db.session.commit()
    return redirect(url_for('user.payment', session_id=session.id))

@user_bp.route('/payment/<int:session_id>', methods=['GET', 'POST'])
@login_required
def payment(session_id):
    session = ParkingSession.query.get_or_404(session_id)
    if session.user_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('user.dashboard'))

    form = PaymentForm()
    if form.validate_on_submit():
        if current_user.wallet_balance >= session.cost:
            current_user.deduct_balance(session.cost)
            session.payment_status = 'paid'
            session.status = 'completed'
            session.end_time = datetime.utcnow()
            db.session.commit()

            payment = PaymentTransaction(
                user_id=current_user.id,
                session_id=session.id,
                amount=session.cost
            )
            db.session.add(payment)

            slot = session.slot
            slot.status = 'available'
            db.session.commit()

            # Open exit gate
            mqtt_publish(Config.TOPIC_GATE_CMD, json.dumps({"exit": True}))
            # 2. Open the specific parking slot gate 
            mqtt_publish(Config.TOPIC_SLOT_CMD, json.dumps({"slot": slot.id, "open": True}))
            gate_log = GateLog(
                session_id=session.id,
                gate_type='exit',
                command='open',
                success=True
            )
            db.session.add(gate_log)
            db.session.commit()

            flash('Payment successful. Exit gate opened. Thank you!', 'success')
            return redirect(url_for('user.dashboard'))
        else:
            flash('Insufficient wallet balance. Please add funds and try again.', 'danger')
            return redirect(url_for('user.add_balance'))

    return render_template('user/payment.html', session=session, form=form)

@user_bp.route('/history')
@login_required
def history():
    sessions = ParkingSession.query.filter_by(user_id=current_user.id).order_by(ParkingSession.start_time.desc()).all()
    return render_template('user/history.html', sessions=sessions)

@user_bp.route('/parking_failed')
@login_required
def parking_failed():
    # Trigger the Flask flash using your base.html styling
    flash('No suitable parking slot available for your vehicle size, or the request timed out.', 'danger')
    
    # Instantly bounce them back to the dashboard
    return redirect(url_for('user.dashboard'))