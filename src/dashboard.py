"""
Dashboard routes for CyberSecure Log System
Provides the main dashboard with security insights and threat data.
"""
from flask import Blueprint, render_template, session, redirect, url_for, jsonify, request
from functools import wraps
import bcrypt
from datetime import datetime, timedelta
from models import get_db
from security import calculate_risk_score, detect_sql_injection, get_client_ip, sanitize_input, log_security_alert, log_threat
from blocking import is_ip_blocked, block_ip, check_recent_failures_by_ip, record_failed_attempt

dashboard_bp = Blueprint('dashboard', __name__)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


@dashboard_bp.route('/dashboard')
@login_required
def home():
    """Main dashboard page — shows logged-in student's details."""
    student_id = session.get('student_id')
    student_name = session.get('student_name', 'User')

    db = get_db()
    try:
        student = db.execute(
            'SELECT * FROM students WHERE student_id = ?', (student_id,)
        ).fetchone()

        return render_template('dashboard.html',
            student_name=student_name,
            student_id=student_id,
            student=student
        )
    finally:
        db.close()


@dashboard_bp.route('/security')
@login_required
def security_center():
    """Security dashboard page — alerts, charts, threat hunting."""
    student_id = session.get('student_id')
    student_name = session.get('student_name', 'User')

    db = get_db()
    try:
        student = db.execute(
            'SELECT * FROM students WHERE student_id = ?', (student_id,)
        ).fetchone()

        failed_logins = db.execute('''
            SELECT COUNT(*) as count FROM login_attempts
            WHERE student_id = ? AND attempt_status = 'FAILED'
            AND timestamp > datetime('now', '-1 day')
        ''', (student_id,)).fetchone()['count']

        total_logins = db.execute('''
            SELECT COUNT(*) as count FROM login_attempts
            WHERE student_id = ?
        ''', (student_id,)).fetchone()['count']

        last_login = db.execute('''
            SELECT ip_address, timestamp FROM login_attempts
            WHERE student_id = ? AND attempt_status = 'SUCCESS'
            ORDER BY timestamp DESC LIMIT 1
        ''', (student_id,)).fetchone()

        alert_counts = db.execute('''
            SELECT severity, COUNT(*) as count FROM security_alerts
            WHERE student_id = ?
            GROUP BY severity
        ''', (student_id,)).fetchall()
        alerts = {row['severity']: row['count'] for row in alert_counts}

        total_system_alerts = db.execute(
            'SELECT COUNT(*) as count FROM security_alerts'
        ).fetchone()['count']

        recent_alerts = db.execute('''
            SELECT * FROM security_alerts
            WHERE student_id = ?
            ORDER BY timestamp DESC LIMIT 10
        ''', (student_id,)).fetchall()

        recent_logins = db.execute('''
            SELECT * FROM login_attempts
            WHERE student_id = ?
            ORDER BY timestamp DESC LIMIT 10
        ''', (student_id,)).fetchall()

        risk_score = calculate_risk_score(student_id)

        unique_ips = db.execute('''
            SELECT COUNT(DISTINCT ip_address) as count FROM login_attempts
            WHERE student_id = ?
        ''', (student_id,)).fetchone()['count']

        sqli_count = db.execute('''
            SELECT COUNT(*) as count FROM security_alerts
            WHERE student_id = ? AND alert_type = 'SQL_INJECTION'
        ''', (student_id,)).fetchone()['count']

        return render_template('security_page.html',
            student=student,
            student_name=student_name,
            student_id=student_id,
            failed_logins=failed_logins,
            total_logins=total_logins,
            last_login=last_login,
            alerts=alerts,
            total_system_alerts=total_system_alerts,
            recent_alerts=recent_alerts,
            recent_logins=recent_logins,
            risk_score=risk_score,
            unique_ips=unique_ips,
            sqli_count=sqli_count
        )
    finally:
        db.close()


@dashboard_bp.route('/api/dashboard/stats')
@login_required
def dashboard_stats():
    """API endpoint for real-time dashboard stats."""
    student_id = session.get('student_id')
    db = get_db()
    try:
        failed_24h = db.execute('''
            SELECT COUNT(*) as count FROM login_attempts
            WHERE student_id = ? AND attempt_status = 'FAILED'
            AND timestamp > datetime('now', '-1 day')
        ''', (student_id,)).fetchone()['count']
        
        success_24h = db.execute('''
            SELECT COUNT(*) as count FROM login_attempts
            WHERE student_id = ? AND attempt_status = 'SUCCESS'
            AND timestamp > datetime('now', '-1 day')
        ''', (student_id,)).fetchone()['count']
        
        alerts_24h = db.execute('''
            SELECT COUNT(*) as count FROM security_alerts
            WHERE student_id = ? AND timestamp > datetime('now', '-1 day')
        ''', (student_id,)).fetchone()['count']
        
        risk_score = calculate_risk_score(student_id)
        
        # Latest alert
        latest_alert = db.execute('''
            SELECT * FROM security_alerts
            WHERE student_id = ?
            ORDER BY timestamp DESC LIMIT 1
        ''', (student_id,)).fetchone()
        
        return jsonify({
            'failed_24h': failed_24h,
            'success_24h': success_24h,
            'alerts_24h': alerts_24h,
            'risk_score': risk_score,
            'latest_alert': dict(latest_alert) if latest_alert else None
        })
    finally:
        db.close()


@dashboard_bp.route('/api/dashboard/login-chart')
@login_required
def login_chart():
    """Login frequency data for charts."""
    student_id = session.get('student_id')
    db = get_db()
    try:
        data = db.execute('''
            SELECT strftime('%Y-%m-%d', timestamp) as day,
                   attempt_status, COUNT(*) as count
            FROM login_attempts
            WHERE student_id = ? AND timestamp > datetime('now', '-14 days')
            GROUP BY day, attempt_status
            ORDER BY day
        ''', (student_id,)).fetchall()
        
        chart_data = {}
        for row in data:
            d = row['day']
            if d not in chart_data:
                chart_data[d] = {'SUCCESS': 0, 'FAILED': 0}
            chart_data[d][row['attempt_status']] = row['count']
        
        return jsonify(chart_data)
    finally:
        db.close()


# ─────────────────────────────────────────────
# ADMIN CONSOLE (TEAM3_CYBER)
# ─────────────────────────────────────────────

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('is_admin'):
            return redirect(url_for('dashboard.admin_login'))
        return f(*args, **kwargs)
    return decorated


@dashboard_bp.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        ip_address = get_client_ip()
        
        # CHECK 1: IS IP PERMANENTLY BLOCKED?
        if is_ip_blocked(ip_address):
            return render_template('admin_login.html',
                                 error='🚨 Your IP address has been blocked due to multiple failed login attempts. Contact administrator to unblock.',
                                 ip_blocked=True,
                                 ip_address=ip_address)
        
        # CHECK 2: SQL INJECTION CHECK
        for field_name, field_value in [('username', username), ('password', password)]:
            is_malicious, pattern = detect_sql_injection(field_value)
            if is_malicious:
                record_failed_attempt(ip_address)
                log_security_alert('ADMIN', 'SQL_INJECTION', 'CRITICAL',
                                 f'SQL Injection attempt in admin login field: {field_name}',
                                 ip_address, f'Pattern: {pattern}')
                log_threat('ADMIN_SQL_INJECTION', ip_address, 'ADMIN', field_value[:500], 100, 'BLOCKED')
                return render_template('admin_login.html',
                                     error='🚨 CRITICAL SQL INJECTION DETECTED! Access attempt blocked and logged.',
                                     sql_injection_detected=True)
        
        # CHECK 3: BRUTE FORCE PROTECTION - Check admin lockout status (59s session lockout)
        admin_lockout_key = 'admin_failed_attempts'
        admin_lockout_time_key = 'admin_lockout_time'
        failed_attempts = session.get(admin_lockout_key, 0)
        lockout_time = session.get(admin_lockout_time_key)
        
        # Check if admin is currently in session lockout
        if lockout_time:
            locked_until = datetime.fromisoformat(lockout_time)
            if datetime.now() < locked_until:
                remaining = int((locked_until - datetime.now()).total_seconds())
                if remaining < 1:
                    remaining = 1
                return render_template('admin_login.html',
                                     error='Admin account temporarily locked due to multiple failed attempts.',
                                     admin_locked=True,
                                     lockout_seconds=remaining)
            else:
                # Session lockout expired - reset
                session.pop(admin_lockout_key, None)
                session.pop(admin_lockout_time_key, None)
                failed_attempts = 0
        
        # CHECK 4: Verify credentials
        if username == 'TEAM3_CYBER' and password == 'KIET@TEAM3':
            # SUCCESS - Clear all lockouts
            session.pop(admin_lockout_key, None)
            session.pop(admin_lockout_time_key, None)
            session['is_admin'] = True
            session['logged_in'] = True
            session['student_name'] = 'Admin (Team 3)'
            
            return redirect(url_for('dashboard.admin_home'))
        else:
            # FAILED ATTEMPT
            failed_attempts += 1
            session[admin_lockout_key] = failed_attempts
            record_failed_attempt(ip_address)
            
            # Log failed attempt (don't use log_security_alert since 'ADMIN' is not a student)
            db = get_db()
            try:
                db.execute('''
                    INSERT INTO security_alerts (student_id, alert_type, severity, message, ip_address, timestamp)
                    VALUES (NULL, 'ADMIN_LOGIN_FAILED', 'HIGH', 'Admin login failed - incorrect credentials', ?, datetime('now'))
                ''', (ip_address,))
                db.commit()
            finally:
                db.close()
            
            # Check if there were recent failures in database (within 24h)
            recent_failures = check_recent_failures_by_ip(ip_address, hours=24)
            
            if failed_attempts >= 3:
                # Activate 59-second session lockout
                lockout_until = datetime.now() + timedelta(seconds=59)
                session[admin_lockout_time_key] = lockout_until.isoformat()
                
                # Check if this is a repeat offender (2+ failures in past 24h)
                if recent_failures['failure_count'] >= 2:
                    # ESCALATE: Permanently block this IP
                    block_ip(ip_address, 
                            f'Permanent block: Multiple brute force attempts (session failure #{failed_attempts}, total in 24h: {recent_failures["failure_count"]})',
                            blocked_by='ADMIN_SECURITY')
                    
                    log_security_alert('ADMIN', 'IP_BLOCKED', 'CRITICAL',
                                     f'IP {ip_address} permanently blocked due to repeated brute force attacks',
                                     ip_address, f'Failed attempts: {failed_attempts}, Recent failures: {recent_failures["failure_count"]}')
                    
                    return render_template('admin_login.html',
                                         error='🔒 IP PERMANENTLY BLOCKED: Multiple failed attempts detected. Contact administrator.',
                                         ip_blocked=True,
                                         permanently_blocked=True,
                                         ip_address=ip_address)
                else:
                    # First offense: 59 second session lockout
                    log_security_alert('ADMIN', 'BRUTE_FORCE', 'CRITICAL',
                                     f'Admin account locked due to 3 failed login attempts from {ip_address}',
                                     ip_address, 'Lockout activated for 59 seconds')
                    
                    return render_template('admin_login.html',
                                         error='🔒 Admin account locked due to 3 failed attempts. Try again after 59 seconds.',
                                         admin_locked=True,
                                         lockout_seconds=59)
            
            remaining_attempts = 3 - failed_attempts
            return render_template('admin_login.html',
                                 error=f'Invalid Admin Credentials. {remaining_attempts} attempts remaining.',
                                 attempts_remaining=remaining_attempts)
    
    # For GET request, show admin login form
    return render_template('admin_login.html')


@dashboard_bp.route('/admin/logout')
def admin_logout():
    session.pop('is_admin', None)
    return redirect(url_for('dashboard.admin_login'))


@dashboard_bp.route('/admin/manage-blocks')
@admin_required
def manage_blocks():
    """Manage blocked IPs."""
    from blocking import get_all_blocked_ips, get_block_audit_history
    
    blocked_ips = get_all_blocked_ips()
    audit_history = get_block_audit_history(limit=50)
    
    return render_template('admin_manage_blocks.html',
                         blocked_ips=blocked_ips,
                         audit_history=audit_history)


@dashboard_bp.route('/admin/api/unblock-ip', methods=['POST'])
@admin_required
def api_unblock_ip():
    """API endpoint to unblock an IP."""
    from blocking import unblock_ip
    
    data = request.get_json()
    ip_address = data.get('ip_address')
    password = data.get('password')
    
    # Verify admin password
    if password != 'KIET@TEAM3':
        return jsonify({'status': 'error', 'message': 'Invalid admin password'}), 401
    
    if not ip_address:
        return jsonify({'status': 'error', 'message': 'Missing IP address'}), 400
    
    try:
        unblock_ip(ip_address, unblocked_by=session.get('student_name', 'ADMIN'), 
                   reason='Manual unblock via admin panel')
        
        log_security_alert('ADMIN', 'IP_UNBLOCKED', 'HIGH',
                         f'IP {ip_address} unblocked by admin',
                         get_client_ip(), f'Unblocked by: {session.get("student_name")}')
        
        return jsonify({'status': 'success', 'message': f'IP {ip_address} unblocked successfully'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@dashboard_bp.route('/admin')
@admin_required
def admin_home():
    """Admin Dashboard — full student management with IP blocking alerts."""
    from blocking import get_all_blocked_ips, get_block_audit_history
    
    db = get_db()
    try:
        students = db.execute('SELECT * FROM students ORDER BY created_at DESC').fetchall()
        
        students_data = []
        for s in students:
            sid = s['student_id']
            # Calculate counts
            sqli_count = db.execute(
                'SELECT COUNT(*) as count FROM security_alerts WHERE student_id = ? AND alert_type = "SQL_INJECTION"',
                (sid,)
            ).fetchone()['count']
            
            total_attacks = db.execute(
                'SELECT COUNT(*) as count FROM security_alerts WHERE student_id = ?',
                (sid,)
            ).fetchone()['count']
            
            risk_score = calculate_risk_score(sid)
            
            students_data.append({
                'student': s,
                'sqli_count': sqli_count,
                'total_attacks': total_attacks,
                'risk_score': risk_score
            })
        
        # Get IP blocking data for critical alerts
        blocked_ips = get_all_blocked_ips()
        recent_blocks = get_block_audit_history(limit=5)
        
        # Get recent security alerts for critical incidents
        critical_alerts = db.execute('''
            SELECT * FROM security_alerts 
            WHERE severity IN ('CRITICAL', 'HIGH')
            ORDER BY timestamp DESC 
            LIMIT 10
        ''').fetchall()
        
        # Count blocked IPs
        total_blocked_ips = len(blocked_ips)
        
        return render_template('admin_dashboard.html', 
                             students_data=students_data,
                             blocked_ips=blocked_ips,
                             recent_blocks=recent_blocks,
                             critical_alerts=critical_alerts,
                             total_blocked_ips=total_blocked_ips)
    finally:
        db.close()


@dashboard_bp.route('/api/admin/update-status', methods=['POST'])
@admin_required
def admin_update_status():
    data = request.get_json()
    sid = data.get('student_id')
    action = data.get('action')
    
    db = get_db()
    try:
        if action == 'lock':
            db.execute('UPDATE students SET is_locked = 1, locked_until = datetime("now", "+100 years") WHERE student_id = ?', (sid,))
        elif action == 'unlock':
            db.execute('UPDATE students SET is_locked = 0, locked_until = NULL WHERE student_id = ?', (sid,))
        db.commit()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()


@dashboard_bp.route('/api/admin/delete-student', methods=['POST'])
@admin_required
def admin_delete_student():
    data = request.get_json()
    sid = data.get('student_id')
    
    db = get_db()
    try:
        # Delete dependencies first (cascade manually as SQLite might not have it enabled)
        db.execute('DELETE FROM security_alerts WHERE student_id = ?', (sid,))
        db.execute('DELETE FROM login_attempts WHERE student_id = ?', (sid,))
        db.execute('DELETE FROM threat_logs WHERE student_id = ?', (sid,))
        db.execute('DELETE FROM otp_records WHERE student_id = ?', (sid,))
        db.execute('DELETE FROM active_sessions WHERE student_id = ?', (sid,))
        db.execute('DELETE FROM students WHERE student_id = ?', (sid,))
        db.commit()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()


# ─────────────────────────────────────────────
# RESET / CLEAR ALL SECURITY ALERTS & LOGS
# ─────────────────────────────────────────────
@dashboard_bp.route('/api/security/reset-alerts', methods=['POST'])
@login_required
def reset_alerts():
    """Clear all security alerts, login attempts, and threat logs for the logged-in student.
       Requires login password verification before proceeding.
       Resets every reading back to 0."""
    student_id = session.get('student_id')
    if not student_id:
        return jsonify({'error': 'Not authenticated.'}), 401

    # Require password in request body
    data = request.get_json() or {}
    password = data.get('password', '')
    if not password:
        return jsonify({'error': 'Password is required to reset alerts.'}), 400

    db = get_db()
    try:
        # Verify password against stored hash
        student = db.execute(
            'SELECT password_hash FROM students WHERE student_id = ?', (student_id,)
        ).fetchone()
        if not student:
            return jsonify({'error': 'Student not found.'}), 404

        if not bcrypt.checkpw(password.encode('utf-8'), student['password_hash'].encode('utf-8')):
            return jsonify({'error': 'Incorrect password. Access denied.'}), 403

        # Password verified — proceed with reset
        # Delete all security alerts for this student
        db.execute('DELETE FROM security_alerts WHERE student_id = ?', (student_id,))
        # Delete all login attempts for this student
        db.execute('DELETE FROM login_attempts WHERE student_id = ?', (student_id,))
        # Delete all threat logs for this student
        db.execute('DELETE FROM threat_logs WHERE student_id = ?', (student_id,))
        # Reset account lock flags
        db.execute('''
            UPDATE students SET is_locked = 0, locked_until = NULL
            WHERE student_id = ?
        ''', (student_id,))
        db.commit()
        return jsonify({'success': True, 'message': 'All alerts and logs cleared. Readings reset to 0.'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()


# ─────────────────────────────────────────────
# STUDENT DETAILS TABLE PAGE
# ─────────────────────────────────────────────
@dashboard_bp.route('/students')
@admin_required
def students_list():
    """Page showing all students in a table."""
    db = get_db()
    try:
        students = db.execute('''
            SELECT * FROM students ORDER BY created_at DESC
        ''').fetchall()

        total_dues = sum(float(s['dues'] or 0) for s in students)

        return render_template('students.html',
                               students=students,
                               total_dues=total_dues)
    finally:
        db.close()


@dashboard_bp.route('/api/students/<student_id>')
@login_required
def get_student(student_id):
    """API: return a single student's data as JSON."""
    db = get_db()
    try:
        s = db.execute('SELECT * FROM students WHERE student_id = ?',
                       (student_id,)).fetchone()
        if not s:
            return jsonify({'error': 'Student not found.'}), 404
        return jsonify({
            'student_id': s['student_id'],
            'first_name': s['first_name'],
            'last_name': s['last_name'],
            'email': s['email'],
            'sex': s['sex'],
            'age': s['age'],
            'branch': s['branch'],
            'year': s['year'],
            'section': s['section'],
            'village': s['village'],
            'state': s['state'],
            'fee': float(s['fee'] or 0),
            'dues': float(s['dues'] or 0),
        })
    finally:
        db.close()


@dashboard_bp.route('/api/students/update', methods=['POST'])
@login_required
def update_student():
    """API: update a student's details (owner-protected on frontend)."""
    data = request.get_json()
    if not data or not data.get('student_id'):
        return jsonify({'error': 'Missing student ID.'}), 400

    sid = data['student_id']
    db = get_db()
    try:
        existing = db.execute('SELECT student_id FROM students WHERE student_id = ?',
                              (sid,)).fetchone()
        if not existing:
            return jsonify({'error': 'Student not found.'}), 404

        db.execute('''
            UPDATE students
            SET first_name=?, last_name=?, email=?,
                sex=?, age=?, branch=?, year=?, section=?,
                village=?, state=?, fee=?, dues=?
            WHERE student_id=?
        ''', (
            data.get('first_name', ''),
            data.get('last_name', ''),
            data.get('email', ''),
            data.get('sex', ''),
            int(data['age']) if data.get('age') and str(data['age']).isdigit() else None,
            data.get('branch', ''),
            int(data['year']) if data.get('year') and str(data['year']).isdigit() else None,
            data.get('section', ''),
            data.get('village', ''),
            data.get('state', ''),
            float(data['fee']) if data.get('fee') else 0,
            float(data['dues']) if data.get('dues') else 0,
            sid
        ))
        db.commit()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()
