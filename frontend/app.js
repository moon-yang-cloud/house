let map, AMapRef, geocoder;
let pickMarker = null;
let listingMarkers = [];
let selected = null; // {lng, lat}

const $ = (id) => document.getElementById(id);

async function boot() {
  const cfg = await fetch("/api/config").then((r) => r.json());
  $("city").value = cfg.default_city || "上海";

  if (!cfg.amap_js_key) {
    $("status").textContent = "未配置高德 JS Key，请在 .env 里填写 AMAP_JS_KEY";
    return;
  }
  if (cfg.amap_js_security) {
    window._AMapSecurityConfig = { securityJsCode: cfg.amap_js_security };
  }
  await loadAMap(cfg.amap_js_key);
  initMap();
  await loadSources();
  bindEvents();
}

function loadAMap(key) {
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = `https://webapi.amap.com/maps?v=2.0&key=${key}&plugin=AMap.Geocoder,AMap.PlaceSearch`;
    s.onload = resolve;
    s.onerror = reject;
    document.head.appendChild(s);
  });
}

function initMap() {
  AMapRef = window.AMap;
  map = new AMapRef.Map("map", { zoom: 12, center: [121.4737, 31.2304] });
  geocoder = new AMapRef.Geocoder({ city: $("city").value });

  map.on("click", (e) => {
    setPoint(e.lnglat.getLng(), e.lnglat.getLat());
  });
}

function setPoint(lng, lat, recenter = false) {
  selected = { lng, lat };
  if (pickMarker) pickMarker.setPosition([lng, lat]);
  else {
    pickMarker = new AMapRef.Marker({
      position: [lng, lat], map,
      icon: "https://webapi.amap.com/theme/v1.3/markers/n/mark_r.png",
    });
  }
  if (recenter) map.setCenter([lng, lat]);
  $("status").textContent = `已选位置：${lng.toFixed(5)}, ${lat.toFixed(5)}`;
}

async function loadSources() {
  const list = await fetch("/api/sources").then((r) => r.json());
  $("sources").innerHTML = list
    .map(
      (s) =>
        `<label><input type="checkbox" class="src-cb" value="${s.name}" checked>${s.display_name}</label>`
    )
    .join("");
}

function bindEvents() {
  $("radius").addEventListener("input", (e) => {
    $("radius-val").textContent = (e.target.value / 1000).toFixed(1);
  });
  $("locate").addEventListener("click", doLocate);
  $("search").addEventListener("click", doSearch);
  $("crawl").addEventListener("click", doCrawl);
  $("detail-close").addEventListener("click", () => $("detail").classList.add("hidden"));
}

function doLocate() {
  const place = $("place").value.trim();
  if (!place) return;
  geocoder.setCity($("city").value);
  geocoder.getLocation(place, (status, result) => {
    if (status === "complete" && result.geocodes.length) {
      const loc = result.geocodes[0].location;
      setPoint(loc.lng, loc.lat, true);
    } else {
      $("status").textContent = "定位失败，试试更具体的地点，或直接点地图选点";
    }
  });
}

function getFilters() {
  const sources = [...document.querySelectorAll(".src-cb:checked")].map((c) => c.value);
  const rooms = $("rooms").value;
  return {
    radius: $("radius").value,
    price_min: $("price-min").value,
    price_max: $("price-max").value,
    rooms: rooms === "4" ? "" : rooms, // 4室及以上暂按不限处理（演示）
    floor_min: $("floor-min").value,
    floor_max: $("floor-max").value,
    sources: sources.join(","),
  };
}

async function doSearch() {
  if (!selected) {
    $("status").textContent = "请先选位置（地图点击或上方定位）";
    return;
  }
  const f = getFilters();
  const params = new URLSearchParams({ lng: selected.lng, lat: selected.lat });
  Object.entries(f).forEach(([k, v]) => {
    if (v !== "" && v != null) params.append(k, v);
  });
  $("status").textContent = "搜索中…";
  const data = await fetch(`/api/search?${params}`).then((r) => r.json());
  renderList(data);
  $("status").textContent = `找到 ${data.length} 条`;
}

async function doCrawl() {
  const city = $("city").value;
  const sources = [...document.querySelectorAll(".src-cb:checked")].map((c) => c.value).join(",");
  $("status").textContent = "正在抓取最新房源（可能需要一会儿）…";
  try {
    const stats = await fetch(
      `/api/crawl?city=${encodeURIComponent(city)}&sources=${sources}&max_items=40`,
      { method: "POST" }
    ).then((r) => r.json());
    const by = Object.entries(stats.by_source || {})
      .map(([k, v]) => `${k}:${v}`)
      .join("  ");
    $("status").textContent = `抓取完成：新增 ${stats.new}，已定位 ${stats.geocoded}\n${by}`;
  } catch (e) {
    $("status").textContent = "抓取失败：" + e;
  }
}

function clearMarkers() {
  listingMarkers.forEach((m) => map.remove(m));
  listingMarkers = [];
}

function renderList(items) {
  $("count").textContent = items.length;
  clearMarkers();
  $("list").innerHTML = items
    .map((it) => {
      const price = it.price ? `<span class="price">¥${it.price}</span>` : "";
      const dist = it.distance != null ? `${(it.distance / 1000).toFixed(1)}km` : "";
      return `<div class="card" data-id="${it.id}">
        <div class="t">${escapeHtml(it.title)}</div>
        <div class="meta">${price}<span>${it.layout || ""}</span><span>${dist}</span><span class="src">${it.source}</span></div>
      </div>`;
    })
    .join("");

  items.forEach((it) => {
    const m = new AMapRef.Marker({ position: [it.lng, it.lat], map });
    m.on("click", () => openDetail(it.id));
    listingMarkers.push(m);
  });

  document.querySelectorAll(".card").forEach((c) => {
    c.addEventListener("click", () => openDetail(c.dataset.id));
  });
}

async function openDetail(id) {
  const d = await fetch(`/api/listing/${id}`).then((r) => r.json());
  if (d.lng && d.lat) map.setCenter([d.lng, d.lat]);

  const tags = [];
  if (d.layout) tags.push(d.layout);
  if (d.area) tags.push(`${d.area}㎡`);
  if (d.floor) tags.push(`${d.floor}楼`);
  if (d.community) tags.push(d.community);

  let nearbyHtml = "";
  if (d.nearby) {
    for (const [grp, pois] of Object.entries(d.nearby)) {
      if (!pois.length) continue;
      nearbyHtml += `<div class="grp"><div class="grp-name">${grp}</div>${pois
        .map((p) => `<div class="poi"><span>${escapeHtml(p.name)}</span><span>${p.distance}m</span></div>`)
        .join("")}</div>`;
    }
  }

  $("detail-content").innerHTML = `
    <h2>${escapeHtml(d.title)}</h2>
    <div class="d-price">${d.price ? "¥" + d.price + " /月" : "价格面议"}</div>
    <div class="tags">${tags.map((t) => `<span>${escapeHtml(t)}</span>`).join("")}</div>
    ${d.description ? `<div class="desc">${escapeHtml(d.description)}</div>` : ""}
    <a class="origin" href="${d.url}" target="_blank" rel="noopener">查看原帖（${d.source}）↗</a>
    <div class="nearby"><h3>📍 周边配套（中介式信息）</h3>${nearbyHtml || "<p class='desc'>暂无周边数据</p>"}</div>
  `;
  $("detail").classList.remove("hidden");
}

function escapeHtml(s) {
  return (s || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

boot();
