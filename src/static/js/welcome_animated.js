// Flying text, shield, data flow, rotating circle, and sound/voice logic
const words = [
    "WELCOME", "TO", "CYBERSECURE", "LOG ANALYSIS", "& THREAT HUNTING SYSTEM"
];
let wordIndex = 0;
let charIndex = 0;
const flyingText = document.getElementById('flyingText');
const voiceEffect = document.getElementById('voiceEffect');
const soundEffect = document.getElementById('soundEffect');
const continueBtn = document.getElementById('continueBtn');

function typeWord() {
    if (wordIndex >= words.length) {
        setTimeout(() => {
            continueBtn.style.display = 'block';
            // Voice prompt for continue
            if ('speechSynthesis' in window) {
                const utter = new SpeechSynthesisUtterance('Click Continue to proceed');
                utter.rate = 1.1;
                window.speechSynthesis.speak(utter);
            }
        }, 800);
        return;
    }
    let word = words[wordIndex];
    if (charIndex < word.length) {
        flyingText.textContent += word[charIndex];
        charIndex++;
        setTimeout(typeWord, 80);
    } else {
        setTimeout(() => {
            flyingText.textContent = '';
            charIndex = 0;
            wordIndex++;
            typeWord();
        }, 900);
    }
}

document.addEventListener('DOMContentLoaded', () => {
    // Start sound effects
    soundEffect.volume = 0.3;
    soundEffect.play();
    voiceEffect.play();
    typeWord();

    // Shield animation
    const shieldCanvas = document.getElementById('shieldCanvas');
    const ctx = shieldCanvas.getContext('2d');
    function drawShield() {
        ctx.clearRect(0, 0, shieldCanvas.width, shieldCanvas.height);
        ctx.save();
        ctx.translate(shieldCanvas.width/2, shieldCanvas.height/2);
        ctx.beginPath();
        ctx.moveTo(0, -80);
        ctx.bezierCurveTo(60, -80, 100, 0, 0, 120);
        ctx.bezierCurveTo(-100, 0, -60, -80, 0, -80);
        ctx.closePath();
        ctx.strokeStyle = '#00ffcc';
        ctx.lineWidth = 6;
        ctx.shadowBlur = 30;
        ctx.shadowColor = '#00ffcc';
        ctx.stroke();
        ctx.restore();
        requestAnimationFrame(drawShield);
    }
    shieldCanvas.width = window.innerWidth;
    shieldCanvas.height = window.innerHeight;
    drawShield();

    // Data flow animation
    const dataFlowCanvas = document.getElementById('dataFlowCanvas');
    const dctx = dataFlowCanvas.getContext('2d');
    let particles = Array.from({length: 60}, () => ({
        x: Math.random()*window.innerWidth,
        y: Math.random()*window.innerHeight,
        speed: 1+Math.random()*2,
        size: 1+Math.random()*2
    }));
    function drawDataFlow() {
        dctx.clearRect(0,0,dataFlowCanvas.width,dataFlowCanvas.height);
        dctx.fillStyle = '#00ffcc88';
        for (let p of particles) {
            dctx.beginPath();
            dctx.arc(p.x, p.y, p.size, 0, 2*Math.PI);
            dctx.fill();
            p.x += p.speed;
            if (p.x > window.innerWidth) p.x = 0;
        }
        requestAnimationFrame(drawDataFlow);
    }
    dataFlowCanvas.width = window.innerWidth;
    dataFlowCanvas.height = window.innerHeight;
    drawDataFlow();

    // Rotating circle animation
    const circleCanvas = document.getElementById('circleCanvas');
    const cctx = circleCanvas.getContext('2d');
    let angle = 0;
    function drawCircle() {
        cctx.clearRect(0,0,circleCanvas.width,circleCanvas.height);
        cctx.save();
        cctx.translate(circleCanvas.width/2, circleCanvas.height/2);
        cctx.rotate(angle);
        cctx.beginPath();
        cctx.arc(0, 0, 90, 0, 2*Math.PI);
        cctx.strokeStyle = '#00ffcc';
        cctx.lineWidth = 5;
        cctx.shadowBlur = 20;
        cctx.shadowColor = '#00ffcc';
        cctx.stroke();
        cctx.restore();
        angle += 0.01;
        requestAnimationFrame(drawCircle);
    }
    circleCanvas.width = 300;
    circleCanvas.height = 300;
    drawCircle();

    // Continue button
    continueBtn.onclick = () => {
        soundEffect.pause();
        window.location.href = '/dashboard';
    };
});
