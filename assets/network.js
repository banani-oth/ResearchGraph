export default function ({ parentElement, data }) {
    const root = parentElement.querySelector(".network");
    root.style.height = data.height + "px";
    const canvas = root.querySelector("canvas");
    const ctx = canvas.getContext("2d");
    const info = root.querySelector(".info");
    const nodes = data.nodes;
    const byId = new Map(nodes.map(n => [n.id, n]));
    const edges = data.edges.map(([a, b, weight]) => [byId.get(a), byId.get(b), weight]);
    const neighbors = new Map(nodes.map(n => [n.id, new Set()]));
    for (const [a, b] of edges) {
        neighbors.get(a.id).add(b.id);
        neighbors.get(b.id).add(a.id);
    }
    const clusters = new Map();
    for (const n of nodes) {
        if (!clusters.has(n.group)) clusters.set(n.group, []);
        clusters.get(n.group).push(n);
    }
    const groups = Array.from(clusters.values()).sort((a, b) => b.length - a.length);
    const colors = ["#008e83","#3374ef","#f28623","#9955dc","#e74488","#17aac6",
                    "#6063df","#04a897","#328ce7","#dc618e","#7352d6","#e49719"];
    let width, height, scale = 1, dx = 0, dy = 0, drag, hovered, selected;
    const goldenAngle = Math.PI * (3 - Math.sqrt(5));

    function layout() {
        width = root.clientWidth;
        height = root.clientHeight;
        const ratio = Math.min(2, devicePixelRatio);
        canvas.width = width * ratio;
        canvas.height = height * ratio;
        ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
        const few = groups.length <= 2;
        const unit = Math.min(width / 1.65, height);
        const size = Math.max(.65, Math.min(1.35, unit / 320));
        groups.forEach((members, index) => {
            const angle = index * goldenAngle + .42;
            const radial = Math.sqrt(index / groups.length);
            let cx = width * (.5 + .387 * radial * Math.cos(angle));
            const cy = height * (.5 + .365 * radial * Math.sin(angle));
            if (groups.length === 2) cx = width * (index ? .74 : .26);
            members.sort((a,b) => b.weight - a.weight || a.id.localeCompare(b.id));
            const span = few ? .38 : Math.min(.26, .405 / Math.sqrt(groups.length));
            members.forEach((node, i) => {
                const theta = i * goldenAngle + index * .84;
                const distance = span * Math.sqrt(i / members.length);
                const xFactor = groups.length === 2 ? .5 : 1;
                node.x = cx + width * distance * Math.cos(theta) * xFactor;
                node.y = cy + height * distance * Math.sin(theta);
                node.color = colors[index % colors.length];
                node.radius = size * (few ? 5 + Math.sqrt(node.weight) : 1.9 + node.weight * .065);
                if (i === 0) node.radius *= 1.55;
            });
        });
        // Le chercheur choisi reste au centre de son réseau personnel.
        if (data.focus) {
            const center = byId.get(data.focus);
            center.x = width / 2;
            center.y = height / 2;
            center.radius = 15 * size;
            const others = nodes.filter(n => n !== center);
            others.forEach((n, i) => {
                const angle = i * 2 * Math.PI / others.length;
                const r = i % 2 ? .30 : .41;
                n.x = center.x + width * r * Math.cos(angle);
                n.y = center.y + height * r * Math.sin(angle);
                n.radius = (4 + Math.sqrt(n.weight)) * size;
            });
        }
        // Garder la disposition des groupes en écartant les points superposés.
        for (let step = 0; step < 14; step++) {
            for (const [i,a] of nodes.entries()) {
                for (let j = i + 1; j < nodes.length; j++) {
                    const b = nodes[j];
                    const x = a.x - b.x, y = a.y - b.y;
                    const min = a.radius + b.radius + 2;
                    if (Math.abs(x) >= min || Math.abs(y) >= min) continue;
                    const d = Math.hypot(x,y) || .01;
                    if (d < min) {
                        const k = (min - d) / d * .5;
                        a.x += x*k; a.y += y*k; b.x -= x*k; b.y -= y*k;
                    }
                }
                a.x = Math.min(width-14, Math.max(14,a.x));
                a.y = Math.min(height-14, Math.max(14,a.y));
            }
        }
        draw();
    }

    function draw() {
        const active = hovered || selected;
        const links = active && neighbors.get(active.id);
        ctx.clearRect(0, 0, width, height);
        ctx.save();
        ctx.translate(width/2 + dx, height/2 + dy);
        ctx.scale(scale,scale);
        ctx.translate(-width/2,-height/2);
        for (const [a,b,weight] of edges) {
            const connected = active === a || active === b;
            const same = a.group === b.group;
            ctx.strokeStyle = connected ? active.color : same ? a.color : "#7891ac";
            ctx.globalAlpha = active ? (connected ? .72 : .025) : same ? .28 : .095;
            ctx.lineWidth = .48 + Math.min(5,weight) * .21;
            ctx.beginPath();
            ctx.moveTo(a.x,a.y);
            ctx.lineTo(b.x,b.y);
            ctx.stroke();
        }
        for (const n of nodes) {
            ctx.globalAlpha = !active || active === n || links.has(n.id) ? 1 : .19;
            ctx.beginPath();
            ctx.arc(n.x,n.y,n.radius + (n === active ? 3 : 0),0,2*Math.PI);
            ctx.fillStyle = n.color;
            ctx.fill();
            ctx.strokeStyle = "#fff";
            ctx.lineWidth = 1.1;
            ctx.stroke();
        }
        ctx.restore();
        if (active) {
            info.hidden = false;
            info.textContent = active.name + " · " + links.size + (links.size === 1 ? " co-auteur" : " co-auteurs");
        } else {
            info.hidden = true;
            const labels = data.focus ? [byId.get(data.focus)] : groups.map(g => g[0]);
            const boxes = [];
            for (const n of labels) {
                if (boxes.length >= (width < 420 ? 2 : 3)) break;
                const x = (n.x - width/2) * scale + width/2 + dx;
                const y = (n.y - height/2) * scale + height/2 + dy;
                if (x < 10 || y < 24 || x > width-10 || y > height-24) continue;
                ctx.font = "600 12px 'Segoe UI', sans-serif";
                const w = ctx.measureText(n.name).width + 18;
                const gap = n.radius * scale + 5;
                const left = x + w + gap < width ? x + gap : x - w - gap;
                if (left < 0 || boxes.some(b => Math.abs(y-b.y)<58 && left<b.left+b.w+24 && left+w+24>b.left)) continue;
                boxes.push({left,y,w});
                ctx.fillStyle="rgba(255,255,255,.96)";
                ctx.strokeStyle="#cdd9e6";
                ctx.beginPath();
                ctx.roundRect(left,y-12,w,24,6);
                ctx.fill(); ctx.stroke();
                ctx.fillStyle="#11233a";
                ctx.fillText(n.name,left+9,y+4);
            }
        }
    }

    function hit(e) {
        const x = (e.offsetX-width/2-dx)/scale + width/2;
        const y = (e.offsetY-height/2-dy)/scale + height/2;
        return nodes.find(n => Math.hypot(x-n.x,y-n.y) < n.radius+3);
    }
    canvas.onpointerdown = e => {
        canvas.setPointerCapture(e.pointerId);
        drag = {x:e.clientX, y:e.clientY, dx, dy};
    };
    canvas.onpointermove = e => {
        if (drag) {
            dx = drag.dx + e.clientX-drag.x;
            dy = drag.dy + e.clientY-drag.y;
            hovered = null;
        } else {
            const next = hit(e);
            if (next === hovered) return;
            hovered = next;
            canvas.style.cursor = hovered ? "pointer" : "grab";
        }
        draw();
    };
    canvas.onpointerup = e => {
        if (drag && Math.hypot(e.clientX-drag.x,e.clientY-drag.y) < 4) {
            const target = hit(e);
            selected = target === selected ? null : target;
            hovered = null;
        }
        drag = null;
        draw();
    };
    canvas.onpointercancel = () => { drag = null; };
    canvas.onpointerleave = () => { hovered = null; draw(); };
    function zoom(factor) {
        const next = Math.min(5, Math.max(.55, scale * factor));
        dx *= next/scale; dy *= next/scale; scale = next;
        draw();
    }
    root.querySelector(".plus").onclick = () => zoom(1.3);
    root.querySelector(".minus").onclick = () => zoom(1/1.3);
    root.querySelector(".reset").onclick = () => {
        scale = 1; dx = dy = 0; hovered = selected = null; draw();
    };
    root.querySelector(".expand").onclick = () => {
        if (root.matches(":fullscreen")) document.exitFullscreen();
        else root.requestFullscreen();
    };
    const observer = new ResizeObserver(layout);
    observer.observe(root);
    return () => observer.disconnect();
}
