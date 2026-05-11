"""
IP Blocking System - Manages persistent IP blocking for admin security
Implements dual-tier blocking: 59s session lockout + permanent IP block on 2nd occurrence
"""
import sqlite3
from datetime import datetime, timedelta
from config import Config


def get_db():
    """Get database connection."""
    conn = sqlite3.connect(Config.DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def is_ip_blocked(ip_address):
    """Check if IP address is currently blocked.
    
    Args:
        ip_address (str): IP to check
        
    Returns:
        bool: True if IP is blocked and active, False otherwise
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id FROM blocked_ips 
            WHERE ip_address = ? AND is_active = 1 AND unblocked_at IS NULL
        ''', (ip_address,))
        result = cursor.fetchone()
        conn.close()
        return result is not None
    except Exception as e:
        print(f"[!] Error checking IP block: {e}")
        return False


def block_ip(ip_address, reason, blocked_by='SYSTEM'):
    """Block an IP address permanently.
    
    Args:
        ip_address (str): IP to block
        reason (str): Reason for blocking
        blocked_by (str): Admin username or SYSTEM
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Insert into blocked_ips
        cursor.execute('''
            INSERT INTO blocked_ips (ip_address, reason, blocked_by, is_active)
            VALUES (?, ?, ?, 1)
        ''', (ip_address, reason, blocked_by))
        
        # Log to audit trail
        cursor.execute('''
            INSERT INTO block_audit_log (ip_address, action, reason, performed_by)
            VALUES (?, ?, ?, ?)
        ''', (ip_address, 'BLOCKED', reason, blocked_by))
        
        conn.commit()
        conn.close()
        
        print(f"[+] IP {ip_address} blocked: {reason}")
        return True
    except sqlite3.IntegrityError:
        # IP already exists, try to reactivate it
        try:
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE blocked_ips 
                SET is_active = 1, unblocked_at = NULL, reason = ?
                WHERE ip_address = ?
            ''', (reason, ip_address))
            cursor.execute('''
                INSERT INTO block_audit_log (ip_address, action, reason, performed_by)
                VALUES (?, ?, ?, ?)
            ''', (ip_address, 'BLOCKED', reason, blocked_by))
            conn.commit()
            conn.close()
            print(f"[+] IP {ip_address} reactivated: {reason}")
            return True
        except Exception as e:
            print(f"[!] Error reactivating block: {e}")
            return False
    except Exception as e:
        print(f"[!] Error blocking IP: {e}")
        return False


def unblock_ip(ip_address, unblocked_by='ADMIN', reason='Manual unblock'):
    """Unblock an IP address.
    
    Args:
        ip_address (str): IP to unblock
        unblocked_by (str): Admin username
        reason (str): Reason for unblocking
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Update blocked_ips
        cursor.execute('''
            UPDATE blocked_ips 
            SET is_active = 0, unblocked_at = datetime('now'), unblocked_by = ?
            WHERE ip_address = ?
        ''', (unblocked_by, ip_address))
        
        # Log to audit trail
        cursor.execute('''
            INSERT INTO block_audit_log (ip_address, action, reason, performed_by)
            VALUES (?, ?, ?, ?)
        ''', (ip_address, 'UNBLOCKED', reason, unblocked_by))
        
        conn.commit()
        conn.close()
        
        print(f"[+] IP {ip_address} unblocked by {unblocked_by}")
        return True
    except Exception as e:
        print(f"[!] Error unblocking IP: {e}")
        return False


def check_recent_failures_by_ip(ip_address, hours=24):
    """Check recent failed login attempts by IP within time window.
    
    Args:
        ip_address (str): IP to check
        hours (int): Time window in hours (default 24)
        
    Returns:
        dict: {'failure_count': int, 'last_failure': datetime or None}
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        cursor.execute('''
            SELECT COUNT(*) as count, MAX(failed_at) as last_failure
            FROM ip_failure_history
            WHERE ip_address = ? AND failed_at > ?
        ''', (ip_address, cutoff_time))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'failure_count': result['count'],
                'last_failure': result['last_failure']
            }
        return {'failure_count': 0, 'last_failure': None}
    except Exception as e:
        print(f"[!] Error checking failures: {e}")
        return {'failure_count': 0, 'last_failure': None}


def record_failed_attempt(ip_address):
    """Record a failed login attempt by IP.
    
    Args:
        ip_address (str): IP that failed
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Check if IP already has recent failures
        cursor.execute('''
            SELECT id, failure_count FROM ip_failure_history
            WHERE ip_address = ? AND failed_at > datetime('now', '-24 hours')
            ORDER BY failed_at DESC LIMIT 1
        ''', (ip_address,))
        
        result = cursor.fetchone()
        
        if result:
            # Update existing record
            cursor.execute('''
                UPDATE ip_failure_history
                SET failure_count = failure_count + 1, last_failure_at = datetime('now')
                WHERE id = ?
            ''', (result['id'],))
        else:
            # Insert new record
            cursor.execute('''
                INSERT INTO ip_failure_history (ip_address, failure_count, last_failure_at)
                VALUES (?, 1, datetime('now'))
            ''', (ip_address,))
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[!] Error recording failed attempt: {e}")


def get_all_blocked_ips():
    """Get all currently blocked IPs.
    
    Returns:
        list: List of dicts with blocked IP info
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT ip_address, reason, blocked_at, blocked_by, unblocked_at, unblocked_by
            FROM blocked_ips
            WHERE is_active = 1 AND unblocked_at IS NULL
            ORDER BY blocked_at DESC
        ''')
        results = cursor.fetchall()
        conn.close()
        return [dict(row) for row in results]
    except Exception as e:
        print(f"[!] Error fetching blocked IPs: {e}")
        return []


def get_block_audit_history(ip_address=None, limit=100):
    """Get block/unblock audit history.
    
    Args:
        ip_address (str): Optional - filter by IP
        limit (int): Maximum records to return
        
    Returns:
        list: List of audit log entries
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        if ip_address:
            cursor.execute('''
                SELECT ip_address, action, reason, performed_by, performed_at
                FROM block_audit_log
                WHERE ip_address = ?
                ORDER BY performed_at DESC
                LIMIT ?
            ''', (ip_address, limit))
        else:
            cursor.execute('''
                SELECT ip_address, action, reason, performed_by, performed_at
                FROM block_audit_log
                ORDER BY performed_at DESC
                LIMIT ?
            ''', (limit,))
        
        results = cursor.fetchall()
        conn.close()
        return [dict(row) for row in results]
    except Exception as e:
        print(f"[!] Error fetching audit history: {e}")
        return []


def clear_old_failure_records(hours=24):
    """Clear failure records older than specified hours.
    
    Args:
        hours (int): Age threshold in hours
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        cursor.execute('''
            DELETE FROM ip_failure_history
            WHERE failed_at < ?
        ''', (cutoff_time,))
        
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[!] Error clearing old records: {e}")
