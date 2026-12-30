export default function ({parentElement, data}) {
    const root = parentElement.querySelector(".atlas");
    const zone = root.querySelector(".map");
    const status = root.querySelector(".etat");
    const map = L.map(zone, {
        zoomSnap: .25, minZoom: 0, maxZoom: 18, scrollWheelZoom: false,
        maxBounds: [[-85,-180],[85,180]], maxBoundsViscosity: 1,
        attributionControl: false, zoomAnimation: false
    });
    L.control.attribution({prefix:false}).addTo(map);
    const points = L.layerGroup().addTo(map);
    const arcs = L.layerGroup().addTo(map);
    const attributionNASA = '<a href="https://www.earthdata.nasa.gov/centers/gibs" target="_blank" rel="noopener">NASA GIBS · Blue Marble</a>';
    // Même projection et même couche NASA que les tuiles de détail.
    const panorama = L.imageOverlay(data.satellite, [[-85.051129,-180],[85.051129,180]], {
        pane:"tilePane", zIndex:1, attribution:attributionNASA, interactive:false
    });
    let mode = "pays", fond = "satellite", cible = null, tuiles, secours, attente;
    let monde = false, detruit = false;
    const bouton = s => root.querySelector(s);
    const groupe = (attribut, valeur) => {
        root.querySelectorAll("[data-" + attribut + "]").forEach(b => {
            b.setAttribute("aria-pressed", String(b.dataset[attribut] === valeur));
        });
    };

    function horsLigne() {
        if (detruit || secours) return;
        clearTimeout(attente);
        if (fond === "satellite") {
            status.textContent = "Satellite · Détail réduit, image locale";
            status.hidden = map.getZoom() < 4;
            return;
        }
        if (tuiles) map.removeLayer(tuiles);
        zone.classList.add("secours");
        secours = L.polygon(data.contours.map(r => r.map(([lon,lat]) => [lat,lon])), {
            interactive:false, color:"#fff", weight:1, fillColor:"#dde8d6",
            fillOpacity:1, attribution:"Natural Earth"
        }).addTo(map).bringToBack();
        status.textContent = "Fond local · Cliquez sur Satellite ou Plan pour réessayer.";
        status.hidden = false;
        groupe("fond", "");
        relier();
    }

    function charger(nom) {
        clearTimeout(attente);
        if (tuiles) map.removeLayer(tuiles);
        if (secours) { map.removeLayer(secours); secours = null; }
        fond = nom;
        groupe("fond", nom);
        const satellite = nom === "satellite";
        if (satellite) panorama.addTo(map);
        else panorama.remove();
        zone.classList.toggle("plan", !satellite);
        zone.classList.remove("secours");
        status.hidden = true;
        map.setMaxZoom(satellite ? 8 : 18);
        const source = satellite
            ? "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_ShadedRelief_Bathymetry/default/GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpg"
            : "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
        const couche = L.tileLayer(source, {
            noWrap:true, updateWhenIdle:true, minZoom:satellite ? 4 : 0, maxZoom:satellite ? 8 : 18,
            attribution:satellite
                ? null
                : '<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a>'
        });
        tuiles = couche;
        let erreurs = 0;
        couche.on("loading", () => {
            erreurs = 0;
            status.hidden = true;
            clearTimeout(attente);
            attente = setTimeout(() => { if (couche === tuiles) horsLigne(); }, 14000);
        });
        couche.on("tileerror", () => erreurs++);
        couche.on("load", () => {
            if (couche !== tuiles) return;
            clearTimeout(attente);
            if (erreurs) horsLigne();
        });
        couche.addTo(map);
    }

    function ajuster(global) {
        monde = global;
        const coords = data[mode].points.map(p => p.position);
        if (global || !coords.length) {
            const z = Math.log2(Math.min(zone.clientWidth/256,zone.clientHeight/198));
            map.setView([16,0], Math.max(0, Math.floor(z*4)/4), {animate:false});
        } else {
            map.fitBounds(coords, {paddingTopLeft:[55,88], paddingBottomRight:[64,60],
                                   maxZoom:6, animate:false});
        }
    }

    function info(titre, texte) {
        const div = document.createElement("div");
        const strong = document.createElement("strong");
        strong.textContent = titre;
        div.append(strong,document.createTextNode(texte));
        return div;
    }

    function trajet(a,b) {
        // Arc quadratique dans le plan de la carte, indépendant du niveau de zoom.
        const p = map.project(a, 5), q = map.project(b, 5);
        const dx = q.x-p.x, dy = q.y-p.y;
        const courbe = (dx < 0 ? 1 : -1) * (Math.abs(dx) > 2*Math.abs(dy) ? .44 : .29);
        return Array.from({length:41}, (_,i) => {
            const t = i/40, s = t*(1-t)*courbe;
            return map.unproject([p.x+t*dx-s*dy, p.y+t*dy+s*dx],5);
        });
    }

    function relier() {
        arcs.clearLayers();
        const liste = data[mode].arcs;
        const lieux = data[mode].points;
        const liens = cible !== null ? liste.filter(([a,b]) => a === cible || b === cible)
            : mode === "villes" ? liste.slice(0,12) : liste;
        const clair = fond === "plan" || secours;
        for (const [a,b,n] of [...liens].reverse()) {
            const A = lieux[a], B = lieux[b];
            const ligne = L.polyline(trajet(A.position,B.position), {
                color: cible !== null ? (clair ? "#bf4004" : "#ffb744") : (clair ? "#1857b9" : "#63e7ff"),
                weight: 1.5 + 2.5*n/liste[0][2], opacity: cible !== null ? .94 : .78,
                bubblingMouseEvents:false
            }).addTo(arcs);
            const nom = A.nom + " – " + B.nom;
            ligne.bindPopup(info(nom,n + (n === 1 ? " article commun" : " articles communs")));
            ligne.on("mouseover", () => ligne.setStyle({color:"#ff8731",opacity:1}));
            ligne.on("mouseout", () => ligne.setStyle({color:cible !== null ?
                (clair ? "#bf4004" : "#ffb744") : (clair ? "#1857b9" : "#63e7ff"), opacity:.85}));
        }
        points.eachLayer(p => p.bringToFront());
    }

    function dessiner() {
        points.clearLayers();
        const lieux = data[mode].points;
        const max = Math.max(1,...lieux.map(p => p.publications));
        const z = map.getZoom();
        if (fond === "satellite" && z < 4) status.hidden = true;
        lieux.forEach((p,i) => {
            const r = (z < 3 ? 3 : 4) + (z < 3 ? 3 : 7) * Math.sqrt(p.publications/max);
            const point = L.circleMarker(p.position, {
                radius:r, weight:2, color:"#fff", fillColor:"#008579",fillOpacity:1,
                bubblingMouseEvents:false
            }).addTo(points);
            const dense = mode === "villes" && p.pays === "Maroc" && z < 6.5;
            const label = document.createElement("span");
            label.textContent = p.nom;
            const direction = ["Maroc","Montréal","Canada","Casablanca","Marrakech"].includes(p.nom) ? "left" :
                ["Belgique","Bruxelles","Tanger"].includes(p.nom) ? "top" : "right";
            point.bindTooltip(label,{permanent:z >= 2.75 && !dense, direction,
                                     offset:[direction === "left" ? -7 : direction==="right" ? 7 : 0, direction==="top" ? -8 : 0]});
            const nom = p.nom + (p.pays ? " · " + p.pays : "");
            const texte = p.publications + (p.publications > 1 ? " publications" : " publication") +
                          " · " + p.chercheurs + (p.chercheurs > 1 ? " chercheurs" : " chercheur");
            function choisir() {
                map.closePopup();
                if (dense) {
                    map.setView(p.position, 7, {animate:false});
                }
                cible = i;
                relier();
                L.popup({offset:[0,-7]}).setLatLng(p.position).setContent(info(nom,texte)).openOn(map);
            }
            point.on("click", choisir);
            const el = point.getElement();
            el.setAttribute("tabindex",0);
            el.setAttribute("role","button");
            el.setAttribute("aria-label",nom + " · " + texte);
            el.addEventListener("keydown",e => {
                if (e.key === "Enter" || e.key === " ") { e.preventDefault(); choisir(); }
            });
        });
        relier();
    }

    function recentrer(global) {
        map.closePopup();
        cible = null;
        ajuster(global);
        dessiner();
    }
    ajuster(false);
    charger(fond);
    dessiner();
    map.on("zoomend",dessiner);
    map.on("popupclose", () => {
        if (cible !== null) { cible = null; relier(); }
    });
    root.querySelectorAll("[data-mode]").forEach(b => {
        b.disabled = !data[b.dataset.mode].points.length;
        b.onclick = () => { mode = b.dataset.mode; groupe("mode",mode); recentrer(false); };
    });
    root.querySelectorAll("[data-fond]").forEach(b => {
        b.onclick = () => { charger(b.dataset.fond); relier(); };
    });
    bouton(".monde").onclick = () => recentrer(true);
    bouton(".reseau").onclick = () => recentrer(false);
    bouton(".plein").onclick = () => {
        if (root.matches(":fullscreen")) document.exitFullscreen();
        else root.requestFullscreen();
    };
    const observer = new ResizeObserver(() => {
        if (!zone.clientWidth) return;
        map.invalidateSize({animate:false});
        if (cible === null) ajuster(monde);
    });
    observer.observe(zone);
    return () => {
        detruit = true;
        clearTimeout(attente);
        observer.disconnect();
        map.remove();
    };
}
