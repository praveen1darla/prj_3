/**
 * CyberVoice — AI Voice Narration for KIET CyberSecure System
 * Uses SpeechSynthesis API for male-voice narration.
 * No visible UI — voice plays automatically after boot sequence starts.
 */
const CyberVoice = (function () {
    const synth = window.speechSynthesis;
    if (!synth) return { narrate: function () { }, gateWelcome: function () { }, init: function () { } };

    let hasNarrated = false;

    /**
     * Speak text with a deep male voice.
     */
    function speak(text, onEnd) {
        synth.cancel();
        const utter = new SpeechSynthesisUtterance(text);
        utter.rate = 0.92;
        utter.pitch = 0.6;   // low pitch for deep male voice
        utter.volume = 1.0;

        // Pick the best male English voice available
        const voices = synth.getVoices();
        const male = voices.find(function (v) {
            return v.lang.startsWith('en') && /male|david|mark|daniel|james|google.*uk/i.test(v.name);
        }) || voices.find(function (v) {
            return v.lang.startsWith('en');
        }) || voices[0];
        if (male) utter.voice = male;

        if (onEnd) utter.onend = onEnd;
        synth.speak(utter);
    }

    /**
     * Called after boot button is clicked — narrates over the loading screen.
     */
    function narrate(onComplete) {
        if (hasNarrated) return;
        hasNarrated = true;

        // Small delay so boot sound starts first
        setTimeout(function () {
            speak(
                'Welcome to KIET Group of Institutions. ' +
                'Department of Computer Science and Engineering. ' +
                'Initializing CyberSecure Log Analysis and Threat Hunting System. ' +
                'Please wait while we set up your secure environment.',
                onComplete
            );
        }, 600);
    }

    /**
     * Called on page load — narrates the initial welcome greeting.
     */
    function gateWelcome(onComplete) {
        const hour = new Date().getHours();
        const greeting = hour < 12 ? 'Good Morning Sir' : 'Good Evening Sir';
        speak(greeting, onComplete);
    }

    /**
     * Speak alert with severity-based voice profile
     * severity: 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW'
     */
    function alertVoice(text, severity) {
        synth.cancel();
        const utter = new SpeechSynthesisUtterance(text);

        // Severity-based voice profile
        switch (severity) {
            case 'CRITICAL':
                utter.rate = 1.2;   // Faster, urgent
                utter.pitch = 0.8;  // Slightly higher
                utter.volume = 1.0; // Max volume
                break;
            case 'HIGH':
                utter.rate = 1.0;   // Normal pace
                utter.pitch = 0.7;  // Mid-low pitch
                utter.volume = 1.0;
                break;
            case 'MEDIUM':
                utter.rate = 0.95;
                utter.pitch = 0.65;
                utter.volume = 0.9;
                break;
            case 'LOW':
            default:
                utter.rate = 0.92;
                utter.pitch = 0.6;
                utter.volume = 0.8;
        }

        // Pick the best male English voice
        const voices = synth.getVoices();
        const male = voices.find(function (v) {
            return v.lang.startsWith('en') && /male|david|mark|daniel|james|google.*uk/i.test(v.name);
        }) || voices.find(function (v) {
            return v.lang.startsWith('en');
        }) || voices[0];
        if (male) utter.voice = male;

        synth.speak(utter);
    }

    /**
     * SQL Injection Alert Voice
     */
    function sqlInjectionAlert() {
        alertVoice(
            'CRITICAL SECURITY ALERT. SQL INJECTION ATTACK DETECTED. ' +
            'Your IP address has been logged. This incident has been reported to administrators. ' +
            'Please contact your system administrator immediately.',
            'CRITICAL'
        );
    }

    /**
     * IP Blocked Alert Voice
     */
    function ipBlockedAlert(ipAddress) {
        const msg = 'CRITICAL SECURITY ALERT. YOUR IP ADDRESS ' + ipAddress + ' HAS BEEN BLOCKED. ' +
            'Multiple failed login attempts detected from your location. ' +
            'Access to this system is temporarily restricted. ' +
            'Please contact your administrator to request an unblock.';
        alertVoice(msg, 'CRITICAL');
    }

    /**
     * IP Permanently Blocked Alert Voice
     */
    function ipPermanentlyBlockedAlert(ipAddress) {
        const msg = 'CRITICAL SECURITY ALERT. YOUR IP ADDRESS ' + ipAddress + ' HAS BEEN PERMANENTLY BLOCKED. ' +
            'Repeated brute force attack attempts have been detected. ' +
            'Your access has been revoked for security reasons. ' +
            'Contact your administrator immediately to request a manual unblock.';
        alertVoice(msg, 'CRITICAL');
    }

    /**
     * Account Lockout Alert Voice
     */
    function accountLockoutAlert(seconds) {
        const msg = 'WARNING. YOUR ACCOUNT HAS BEEN TEMPORARILY LOCKED FOR SECURITY. ' +
            'Please wait ' + seconds + ' seconds before attempting to login again.';
        alertVoice(msg, 'CRITICAL');
    }

    /**
     * Failed Login Alert Voice
     */
    function failedLoginAlert(attemptCount) {
        const remaining = 3 - attemptCount;
        const msg = 'LOGIN FAILED. ' + remaining + ' attempt remaining. ' +
            'Please check your credentials and try again.';
        alertVoice(msg, 'HIGH');
    }

    /**
     * Wrong Admin Password Alert Voice
     */
    function adminPasswordFailureAlert() {
        alertVoice(
            'CRITICAL. UNAUTHORIZED ADMIN ACCESS ATTEMPT DETECTED. ' +
            'Wrong admin password entered. Security alert has been logged. ' +
            'This incident will be reviewed by administrators.',
            'CRITICAL'
        );
    }

    /**
     * High Risk Score Alert Voice
     */
    function highRiskScoreAlert(riskScore) {
        const msg = 'WARNING. YOUR ACCOUNT SECURITY RISK SCORE IS CRITICAL AT ' +
            riskScore + ' PERCENT. IMMEDIATE ACTION REQUIRED. ' +
            'Please contact your administrator for a security review.';
        alertVoice(msg, 'CRITICAL');
    }

    /**
     * OTP Failed Alert Voice
     */
    function otpFailedAlert(attempts) {
        const remaining = 3 - attempts;
        const msg = 'OTP VERIFICATION FAILED. ' + remaining + ' attempt remaining. ' +
            'Please enter the correct One-Time Password sent to your email.';
        alertVoice(msg, 'MEDIUM');
    }

    /**
     * Security Incident Alert Voice
     */
    function securityIncidentAlert(incidentType) {
        alertVoice(
            'SECURITY INCIDENT DETECTED. ' + incidentType + '. ' +
            'Your account has been flagged for suspicious activity. ' +
            'Please verify your identity through your email.',
            'HIGH'
        );
    }

    function init() {
        // Pre-load voices (some browsers load asynchronously)
        if (synth.getVoices().length === 0) {
            synth.addEventListener('voiceschanged', function () { }, { once: true });
        }
    }

    return {
        narrate: narrate,
        gateWelcome: gateWelcome,
        speak: speak,
        alertVoice: alertVoice,
        sqlInjectionAlert: sqlInjectionAlert,
        ipBlockedAlert: ipBlockedAlert,
        ipPermanentlyBlockedAlert: ipPermanentlyBlockedAlert,
        accountLockoutAlert: accountLockoutAlert,
        failedLoginAlert: failedLoginAlert,
        adminPasswordFailureAlert: adminPasswordFailureAlert,
        highRiskScoreAlert: highRiskScoreAlert,
        otpFailedAlert: otpFailedAlert,
        securityIncidentAlert: securityIncidentAlert,
        init: init
    };
})();

// Auto-init
document.addEventListener('DOMContentLoaded', function () {
    CyberVoice.init();
});
