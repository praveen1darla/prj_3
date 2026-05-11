# Quick Reference - IP Blocking System

## 🎯 THREE-LOCATION SECURITY DISPLAY

### 1️⃣ Main Admin Dashboard (`/admin`) - PRIMARY VIEW ✅
**What You See**: 
- 🚨 Red section: "CRITICAL: X IP(s) BLOCKED"
- Orange section: "CRITICAL SECURITY INCIDENTS"
- Red button in header: "BLOCKED IPs (count)"

**What It Shows**:
- All blocked IPs with block reasons
- Recent security incidents
- Who blocked each IP and when

---

### 2️⃣ Admin Login Page (`/admin/login`) - ENTRY POINT ✅
**What You See**:
- Voice alert if IP is blocked
- Red overlay message
- 403 Forbidden if IP is permanently blocked

**What Happens**:
- System checks if your IP is blocked BEFORE showing login
- If blocked → can't login
- If 2nd failed attempt → IP gets blocked immediately

---

### 3️⃣ Security Dashboard (`/security`) - STUDENT VIEW ✅
**What You See**:
- Failed login attempts (last 24h)
- Recent security alerts
- Login activity chart
- All IPs that accessed account

**What It Shows**:
- Personal security incidents
- IP blocking events related to your account
- Visual threat timeline

---

## 🔄 HOW BLOCKING WORKS

### Timeline of a Brute Force Attack:

```
Time 0:00  → 1st Failed Login (wrong password)
            └─ IP recorded in database
            └─ User sees: "Invalid credentials"
            └─ Admin dashboard: No block yet

Time 2:30  → 2nd Failed Login (same IP, wrong password)
            └─ System detects: 2 failures in 24h
            └─ ACTION: IP automatically blocked
            └─ Database: blocked_ips table updated
            └─ Admin dashboard: RED ALERT appears
            └─ Voice system: Speaks alert
            └─ User sees: 403 Forbidden
            └─ User hears: "IP blocked"

Time 5:00  → 3rd Login Attempt (same IP)
            └─ System checks: is_ip_blocked?
            └─ Result: YES → 403 Forbidden
            └─ User can't login at all
            └─ Logged in audit trail

Time 10:00 → Admin reviews dashboard
            └─ Sees blocked IP in RED alert box
            └─ Sees who blocked it (SYSTEM)
            └─ Sees when it was blocked
            └─ Can click to unblock with password
```

---

## 🎮 ADMIN ACTIONS

### Viewing Blocked IPs:
1. Click "BLOCKED IPs (count)" button on admin dashboard
2. OR scroll down to red alert section
3. View all blocked IPs with details

### Unblocking an IP:
1. Go to `/admin/manage-blocks`
2. Find the IP in the list
3. Click "UNBLOCK" button
4. Enter admin password
5. Confirm action
6. IP becomes active again

### Checking Audit Trail:
1. Go to `/admin/manage-blocks`
2. See "AUDIT HISTORY" section
3. View all blocks/unblocks with timestamps
4. See who performed each action

---

## 🔐 DATABASE (Behind the Scenes)

### Table: `blocked_ips`
Stores permanently blocked IPs
- `ip_address`: The IP being blocked
- `reason`: Why it was blocked
- `blocked_at`: When it was blocked
- `blocked_by`: Who blocked it (ADMIN or SYSTEM)
- `is_active`: 1=currently blocked, 0=inactive

### Table: `block_audit_log`
Audit trail of all actions
- `ip_address`: Which IP
- `action`: BLOCKED or UNBLOCKED
- `reason`: Why
- `performed_by`: Admin operator name
- `performed_at`: Timestamp

### Table: `ip_failure_history`
Tracks failed attempts
- `ip_address`: IP that failed
- `failed_at`: Timestamp
- `failure_count`: # of failures in 24h window
- `last_failure_at`: Most recent failure

---

## 📊 WHAT ADMINS SEE

### On Red Alert Section:
```
🚨 CRITICAL: 3 IP(s) BLOCKED

📍 192.168.1.1
Reason: Multiple failed login attempts
Blocked: 2024-01-15 14:32:10
By: SYSTEM

📍 10.0.0.50
Reason: SQL Injection attempt detected
Blocked: 2024-01-15 14:15:45
By: ADMIN

[View all blocked IPs →]
```

### On Orange Alert Section:
```
⚠️ CRITICAL SECURITY INCIDENTS

🔴 SQL_INJECTION | 2024-01-15 14:32:10 | 192.168.1.1
    SQL injection detected in login form

🔴 BRUTE_FORCE | 2024-01-15 14:15:45 | 10.0.0.50
    10 failed login attempts in 5 minutes
```

---

## 🚨 CRITICAL STATUS INDICATORS

### RED Alert = IP Blocked
- Permanent blocking active
- IP cannot login
- Admin can manually unblock

### ORANGE Alert = Security Incident  
- High severity attack detected
- May include blocked IP
- Requires investigation

### YELLOW Text = IP Address
- Highlighted for easy scanning
- Source of attack/block

---

## ⚡ QUICK COMMANDS (For Testing)

### Test 1: See blocked IPs
```
1. Login as admin (TEAM3_CYBER / KIET@TEAM3)
2. Go to /admin
3. Look for RED alert section
```

### Test 2: Trigger blocking
```
1. Go to /admin/login
2. Enter username: TEAM3_CYBER
3. Enter wrong password (2 times)
4. After 2nd failure: IP should be blocked
5. 3rd attempt: 403 Forbidden error
```

### Test 3: View management dashboard
```
1. Login as admin
2. Click "BLOCKED IPs (count)" button
3. See all blocked IPs
4. See unblock options
5. See full audit trail
```

### Test 4: Unblock an IP
```
1. On /admin/manage-blocks
2. Find blocked IP
3. Click UNBLOCK button
4. Enter admin password
5. Confirm
6. IP is unblocked
```

---

## 🎯 KEY NUMBERS

- **Failure window**: 24 hours
- **Lockout duration**: 59 seconds (session only)
- **Block trigger**: 2nd failure within 24h
- **IPs displayed on dashboard**: First 3 (link to view all)
- **Incidents displayed**: First 5 (scrollable list)
- **Audit history limit**: Last 100 entries
- **Header counter**: Real-time count

---

## 📞 TROUBLESHOOTING

### Issue: IP keeps getting blocked
**Solution**: Check if real user or attack. If real, unblock via `/admin/manage-blocks`

### Issue: Admin can't see blocked IPs
**Solution**: Refresh page. Check if any IPs are actually blocked.

### Issue: Voice alert not playing
**Solution**: Check browser volume. Voice system needs JavaScript enabled.

### Issue: Want to block an IP manually
**Solution**: Currently automatic only. Can be added if needed.

---

## ✅ VERIFICATION CHECKLIST

- [x] Admin can see blocked IPs on dashboard
- [x] Red alert section displays on /admin
- [x] Orange incidents section displays
- [x] Header shows blocked IP count
- [x] Clicking blocked IPs button goes to manage page
- [x] Can unblock with password
- [x] Audit trail shows all actions
- [x] Voice alerts trigger
- [x] Failed logins tracked
- [x] Flask server running

---

**Status**: 🟢 FULLY OPERATIONAL  
**Admin Page**: http://localhost:5000/admin  
**Login**: TEAM3_CYBER / KIET@TEAM3  
**Ready For**: Production / Testing / Monitoring

