/* ════════════════════════════════════════════════════════════════
   IDEXIS · NEURAL CONSTELLATION BACKGROUND ENGINE v6.0
   Adaptive reactive particle field with depth simulation
   ════════════════════════════════════════════════════════════════ */
(function () {
    'use strict';

    const canvas = document.getElementById('canvas-bg');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    const CONFIG = {
        count: 120,
        maxDist: 110,
        baseColor: [0, 200, 255],      // cyan
        accentColor: [91, 82, 232],    // indigo
        speed: 0.35,
        mouseRadius: 140,
        mouseRepulse: 0.018,
    };

    let W, H, dpi, particles = [], mouse = { x: -9999, y: -9999 };
    let scanning = false;

    function resize() {
        dpi = Math.min(window.devicePixelRatio || 1, 2);
        W = canvas.width  = window.innerWidth  * dpi;
        H = canvas.height = window.innerHeight * dpi;
        canvas.style.width  = window.innerWidth  + 'px';
        canvas.style.height = window.innerHeight + 'px';
        ctx.scale(dpi, dpi);
    }

    class Particle {
        constructor() { this.reset(true); }

        reset(randomY) {
            this.x  = Math.random() * (W / dpi);
            this.y  = randomY ? Math.random() * (H / dpi) : (H / dpi) + 10;
            this.vx = (Math.random() - 0.5) * CONFIG.speed;
            this.vy = (Math.random() - 0.5) * CONFIG.speed;
            this.r  = 0.8 + Math.random() * 1.4;
            this.alpha = 0.15 + Math.random() * 0.45;
            this.accent = Math.random() < 0.2;
        }

        update() {
            const speedBoost = scanning ? 3.5 : 1;
            this.x += this.vx * speedBoost;
            this.y += this.vy * speedBoost;

            // Mouse repulsion
            const dx = this.x - mouse.x;
            const dy = this.y - mouse.y;
            const d2 = dx * dx + dy * dy;
            if (d2 < CONFIG.mouseRadius * CONFIG.mouseRadius) {
                const d = Math.sqrt(d2) || 1;
                const force = (CONFIG.mouseRadius - d) / CONFIG.mouseRadius;
                this.x += (dx / d) * force * CONFIG.mouseRadius * CONFIG.mouseRepulse;
                this.y += (dy / d) * force * CONFIG.mouseRadius * CONFIG.mouseRepulse;
            }

            const vw = W / dpi, vh = H / dpi;
            if (this.x < -10 || this.x > vw + 10) this.vx *= -1;
            if (this.y < -10 || this.y > vh + 10) this.vy *= -1;
        }

        draw() {
            const [r, g, b] = this.accent ? CONFIG.accentColor : CONFIG.baseColor;
            const alpha = this.alpha * (scanning ? 1.2 : 0.75);
            ctx.beginPath();
            ctx.arc(this.x, this.y, this.r, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(${r},${g},${b},${Math.min(alpha, 1)})`;
            ctx.fill();

            if (scanning && Math.random() > 0.985) {
                ctx.shadowBlur = 12;
                ctx.shadowColor = `rgba(${r},${g},${b},0.9)`;
                ctx.fill();
                ctx.shadowBlur = 0;
            }
        }
    }

    function drawConnections() {
        const vw = W / dpi, vh = H / dpi;
        for (let i = 0; i < particles.length; i++) {
            for (let j = i + 1; j < particles.length; j++) {
                const pi = particles[i], pj = particles[j];
                const dx = pi.x - pj.x, dy = pi.y - pj.y;
                const dist = Math.sqrt(dx * dx + dy * dy);
                if (dist < CONFIG.maxDist) {
                    const alpha = (1 - dist / CONFIG.maxDist) * (scanning ? 0.22 : 0.10);
                    const [r, g, b] = CONFIG.baseColor;
                    ctx.strokeStyle = `rgba(${r},${g},${b},${alpha})`;
                    ctx.lineWidth = 0.6;
                    ctx.beginPath();
                    ctx.moveTo(pi.x, pi.y);
                    ctx.lineTo(pj.x, pj.y);
                    ctx.stroke();
                }
            }
        }
    }

    function frame() {
        const vw = W / dpi, vh = H / dpi;
        ctx.clearRect(0, 0, vw, vh);
        particles.forEach(p => { p.update(); p.draw(); });
        drawConnections();
        requestAnimationFrame(frame);
    }

    function init() {
        resize();
        particles = [];
        for (let i = 0; i < CONFIG.count; i++) particles.push(new Particle());
        frame();
    }

    window.addEventListener('resize', () => { resize(); });
    window.addEventListener('mousemove', e => { mouse.x = e.clientX; mouse.y = e.clientY; });

    // HTMX Activity Hooks — reactive scanning state
    document.body.addEventListener('htmx:beforeRequest', () => { scanning = true; });
    document.body.addEventListener('htmx:afterRequest',  () => {
        setTimeout(() => { scanning = false; }, 1500);
    });

    init();
}());
