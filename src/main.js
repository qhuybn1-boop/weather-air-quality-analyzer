'use strict';

const $ = id => document.getElementById(id);
const pageSizes = [5, 10, 20];
const metrics = {
  temp: {name: 'Nhiệt độ', color: 'var(--temp)', unit: '°C', source: 'Open-Meteo'},
  rh: {name: 'Độ ẩm', color: 'var(--rh)', unit: '%', source: 'Open-Meteo'},
  pm25: {name: 'PM2.5', color: 'var(--pm25)', unit: 'µg/m³', source: 'OpenAQ'},
};
const qualityLabels = {
  complete: 'Đầy đủ',
  incomplete: 'Có thiếu sót',
  missing_metric: 'Không đủ để phân tích',
  unknown: 'Chưa kiểm tra',
  no_hours: 'Chưa có giờ hoàn tất',
};
const sourceNames = {openaq: 'OpenAQ', openmeteo: 'Open-Meteo'};
const number = new Intl.NumberFormat('vi-VN', {maximumFractionDigits: 2});
const countries = new Intl.DisplayNames(['vi'], {type: 'region'});
const state = {
  filters: null, detailRange: null, page: 1, pageSize: 20, total: 0, stations: [], station: null,
  interval: 'hour', series: null, mode: null, listingToken: 0, readToken: 0,
  listing: false, reading: false, refreshing: false,
  pendingRange: null,
};

function node(tag, content, className) {
  const element = document.createElement(tag);
  element.textContent = content;
  if (className) element.className = className;
  return element;
}

const fmt = value => value == null ? '—' : number.format(value);
const coordinates = station => [station.latitude, station.longitude].map(v => Number(v).toFixed(2)).join(', ');

function notice(id, content = '', kind = '') {
  const element = $(id);
  element.textContent = content;
  element.classList.toggle('error', kind === 'error');
  element.classList.toggle('success', kind === 'success');
  element.hidden = !content;
}

async function api(path, body) {
  const options = body === undefined ? {} : {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body),
  };
  const response = await fetch(path, options);
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error('Backend trả phản hồi không hợp lệ.');
  }
  if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
  return data;
}

async function reportErrors(action, target) {
  try {
    await action();
  } catch (error) {
    notice(target, error.message, 'error');
  }
}

function dateInZone(date, zone) {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit',
  }).formatToParts(date);
  const get = key => parts.find(part => part.type === key).value;
  return `${get('year')}-${get('month')}-${get('day')}`;
}

function quickRange(days, zone) {
  const end_date = dateInZone(new Date(), zone);
  const first = new Date(end_date + 'T12:00:00Z');
  first.setUTCDate(first.getUTCDate() - days + 1);
  return {start_date: first.toISOString().slice(0, 10), end_date};
}

function timezoneLabel(zone, endDate) {
  const date = endDate ? new Date(endDate + 'T12:00:00Z') : new Date();
  const offset = new Intl.DateTimeFormat('en', {timeZone: zone, timeZoneName: 'shortOffset'})
    .formatToParts(date).find(part => part.type === 'timeZoneName').value;
  return `${zone} (${offset === 'GMT' ? 'UTC+0' : offset.replace('GMT', 'UTC')})`;
}

function localTime(timestamp, zone = state.station?.timezone) {
  if (!timestamp) return 'Chưa có dữ liệu';
  if (!timestamp.includes('T')) return timestamp;
  return new Intl.DateTimeFormat('vi-VN', {
    timeZone: zone, dateStyle: 'short', timeStyle: 'short',
  }).format(new Date(timestamp));
}

function readRange(start, end) {
  const start_date = $(start).value;
  const end_date = $(end).value;
  if (!start_date || !end_date || start_date > end_date) {
    throw new Error('Kiểm tra ngày bắt đầu và ngày kết thúc.');
  }
  return {start_date, end_date};
}

function renderPagination() {
  const first = state.total ? (state.page - 1) * state.pageSize + 1 : 0;
  const last = Math.min(state.page * state.pageSize, state.total);
  $('count').textContent = first ? `Hiển thị ${first}–${last} trong ${state.total} trạm` : '0 trạm';
  $('page').textContent = state.page;
  $('prev').disabled = state.listing || state.page === 1;
  $('next').disabled = state.listing || last >= state.total;
}

function renderStations(stations, endDate) {
  const rows = stations.map(station => {
    const row = node('tr', '');
    const country = /^[A-Z]{2}$/.test(station.country) ? countries.of(station.country) : station.country || '—';
    const region = node('td', country);
    region.dataset.label = 'Quốc gia';
    const zone = node('td', timezoneLabel(station.timezone, endDate));
    zone.dataset.label = 'Múi giờ';
    const coords = node('td', coordinates(station));
    coords.dataset.label = 'Tọa độ';
    const status = node('td', '');
    status.append(node('span', qualityLabels[station.coverage_state] || qualityLabels.unknown, 'badge ' + station.coverage_state));
    const action = node('td', '');
    const open = node('button', 'Xem');
    open.type = 'button';
    open.setAttribute('aria-label', 'Xem ' + station.name);
    open.addEventListener('click', () => selectStation(station));
    action.append(open);
    row.append(node('td', station.name), region, zone, coords, status, action);
    return row;
  });
  if (!rows.length) {
    const row = node('tr', '', 'empty-row');
    const cell = node('td', 'Không tìm thấy trạm. Đổi bộ lọc hoặc nhập danh mục OpenAQ.');
    cell.colSpan = 6;
    row.append(cell);
    rows.push(row);
  }
  $('stations').replaceChildren(...rows);
}

async function loadStations(page = 1, filters = state.filters) {
  const token = ++state.listingToken;
  state.listing = true;
  renderPagination();
  notice('catalogue-message');
  try {
    const query = new URLSearchParams({...filters, featured_only: filters.featured_only !== false, page, page_size: state.pageSize});
    const data = await api('/api/stations?' + query);
    if (token !== state.listingToken) return;
    state.page = data.page;
    state.total = data.total;
    state.stations = data.items;
    state.filters = filters;
    const options = data.timezones.map(zone => new Option(timezoneLabel(zone, filters.end_date), zone));
    if (filters.timezone_name && !data.timezones.includes(filters.timezone_name)) {
      options.push(new Option(timezoneLabel(filters.timezone_name, filters.end_date), filters.timezone_name));
    }
    $('zone').replaceChildren(new Option('Tất cả múi giờ', ''), ...options);
    $('zone').value = filters.timezone_name;
    renderStations(data.items, filters.end_date);
  } finally {
    if (token === state.listingToken) {
      state.listing = false;
      renderPagination();
    }
  }
}

function detailHeading(lastFetch) {
  const {station, detailRange, mode} = state;
  $('station-title').textContent = station.name;
  const details = ['Tọa độ ' + coordinates(station), timezoneLabel(station.timezone, detailRange.end_date)];
  if (lastFetch) details.push('Cập nhật lần cuối ' + localTime(lastFetch));
  if (mode === 'demo') details.push('Dữ liệu mẫu');
  $('station-meta').textContent = details.join(' · ');
  $('station-source').textContent = [
    'Nhà cung cấp: ' + (station.provider || 'Chưa có thông tin'),
    'Giấy phép: ' + (station.license || 'Xem điều kiện của nguồn'),
    'Cảm biến: ' + (station.sensor_id ?? 'Chưa có'),
  ].join(' · ');
}

function showView(detail, focus = false) {
  const showingDetail = detail && state.station;
  $('catalogue').hidden = Boolean(showingDetail);
  $('dashboard').hidden = !showingDetail;
  $('current-view').textContent = showingDetail ? 'Thông tin trạm' : 'Danh mục trạm';
  const active = showingDetail ? 'nav-data' : 'nav-catalogue';
  for (const id of ['nav-data', 'nav-catalogue']) {
    if (id === active) $(id).setAttribute('aria-current', 'page');
    else $(id).removeAttribute('aria-current');
  }
  if (focus) (showingDetail ? $('station-title') : $('catalogue-title')).focus();
}

function setDetailRange(range) {
  state.detailRange = range;
  $('start').value = range.start_date;
  $('end').value = range.end_date;
}

function openDetail() {
  if (!state.station) {
    const hash = location.hash;
    if (hash.startsWith('#station-')) {
      const stationId = parseInt(hash.slice(9), 10);
      const station = state.stations.find(s => s.id === stationId);
      if (station) {
        selectStation(station);
        return;
      }
    }
    const [first] = state.stations;
    if (first) selectStation(first);
    else {
      history.replaceState(null, '', '#dia-diem');
      showView(false, true);
      notice('catalogue-message', 'Chọn hoặc nhập một trạm để xem dữ liệu đã lưu.');
    }
    return;
  }
  showView(true, true);
}

async function route() {
  const hash = location.hash;
  if (hash.startsWith('#station-')) {
    const stationId = parseInt(hash.slice(9), 10);
    let station = state.stations.find(s => s.id === stationId);
    if (!station) {
      try {
        const data = await api('/api/locations/' + stationId);
        station = data;
      } catch {
        // Station not found or error
      }
    }
    if (station) {
      selectStation(station);
      return;
    }
    // Fall through to catalogue if station not found
    history.replaceState(null, '', '#dia-diem');
  }
  if (hash === '#du-lieu') openDetail();
  else showView(false, Boolean(hash));
}

function selectStation(station) {
  ++state.readToken;
  state.station = station;
  state.series = null;
  state.reading = false;
  const localToday = dateInZone(new Date(), station.timezone);
  const {start_date, end_date} = state.filters;
  setDetailRange({
    start_date: start_date > localToday ? localToday : start_date,
    end_date: end_date > localToday ? localToday : end_date,
  });
  detailHeading();
  $('range-label').textContent = '';
  $('stats').replaceChildren();
  $('raw').replaceChildren();
  $('runs').replaceChildren();
  $('schedule-status').textContent = '';
  $('coverage').textContent = 'Đang đọc';
  $('coverage').className = 'badge unknown';
  $('coverage-note').textContent = '';
  renderReadings();
  drawChart();
  notice('message');
  location.hash = '#station-' + station.id;
  showView(true, true);
  reportErrors(() => loadData(), 'message');
  reportErrors(loadSchedule, 'message');
}

function renderReadings(values) {
  $('cards').setAttribute('aria-busy', !values);
  for (const [code, metric] of Object.entries(metrics)) {
    const reading = values?.[code];
    $(code + '-value').textContent = fmt(reading?.value);
    $(code + '-time').textContent = reading?.observed_at
      ? (code === 'pm25' && reading.dataset?.includes('open-meteo') ? 'Open-Meteo fallback' : metric.source) + ' · ' + localTime(reading.observed_at)
      : values ? 'Chưa có số đo đã lưu' : 'Đang đọc số đo…';
  }
}

function appendRow(body, values) {
  const row = node('tr', '');
  values.forEach(value => row.append(node('td', value)));
  body.append(row);
}

function renderSeries(data, latest, runs, range) {
  renderReadings(latest.metrics);
  const lastFetch = runs.items.find(run => run.status === 'success');
  detailHeading(lastFetch?.fetched_at);
  $('range-label').textContent = `${range.start_date} – ${range.end_date}`;
  $('coverage').className = 'badge ' + data.coverage_state;
  $('coverage').textContent = qualityLabels[data.coverage_state] || qualityLabels.unknown;

  const missing = [];
  $('stats').replaceChildren();
  for (const [code, metric] of Object.entries(metrics)) {
    const stat = data.statistics[code];
    const coverage = stat.coverage == null ? '—' : fmt(stat.coverage) + ' %';
    appendRow($('stats'), [
      `${metric.name} (${metric.unit})`, fmt(stat.min), fmt(stat.avg), fmt(stat.max),
      coverage + (stat.expected_count ? ` · ${stat.valid_count}/${stat.expected_count} giờ` : ''),
    ]);
    if (stat.coverage != null && stat.coverage < 100) {
      missing.push(`${metric.name} thiếu ${fmt(100 - stat.coverage)}%`);
    }
  }
  const note = data.coverage_state === 'no_hours' ? 'Khoảng này chưa có giờ hoàn tất.'
    : data.coverage_state === 'unknown' ? 'Chưa có lần tải thành công phủ toàn bộ khoảng này. Tỷ lệ trong bảng là tạm tính.'
      : missing.length ? missing.join(' · ') + ' số giờ được yêu cầu.' : 'Có đủ số đo cho cả ba chỉ số trong khoảng đã chọn.';
  $('coverage-note').textContent = note;

  $('raw').replaceChildren();
  for (const point of data.points.slice(0, 500)) {
    appendRow($('raw'), [localTime(point.time), fmt(point.temp), fmt(point.rh), fmt(point.pm25)]);
  }
  $('runs').replaceChildren();
  const latestBySource = new Map();
  for (const run of runs.items) {
    appendRow($('runs'), [
      sourceNames[run.source] || run.source, localTime(run.fetched_at), run.status, run.error_message || run.dataset || '—',
    ]);
    if (!latestBySource.has(run.source)) latestBySource.set(run.source, run);
  }
  const failures = [...latestBySource.values()].filter(run => run.status === 'error');
  notice('message', failures.length
    ? 'Có nguồn lỗi ở lần tải gần nhất. Dữ liệu đã lưu vẫn có thể xem lại.\n' +
      failures.map(run => `${sourceNames[run.source] || run.source}: ${run.error_message}`).join('\n')
    : '', failures.length ? 'error' : '');
  drawChart();
}

function updateActions() {
  $('refresh').disabled = state.refreshing;
  const rangeMatches = state.series && state.detailRange &&
    state.series.range.start_date === state.detailRange.start_date &&
    state.series.range.end_date === state.detailRange.end_date;
  $('export').disabled = state.refreshing || state.reading || !state.series?.data.points.length || !rangeMatches;
  for (const control of document.querySelectorAll('#detail-filters input, #read, [data-days], [data-interval]')) {
    control.disabled = state.refreshing;
  }
}

async function loadData() {
  const token = ++state.readToken;
  const range = state.detailRange;
  const stationId = state.station.id;
  state.reading = true;
  updateActions();
  $('loading').textContent = 'Đang đọc dữ liệu đã lưu…';
  $('loading').hidden = false;
  try {
    const query = new URLSearchParams({...range, station_id: stationId, interval: state.interval});
    const [data, latest, runs, correlation] = await Promise.all([
      api('/api/series?' + query),
      api('/api/latest?station_id=' + stationId),
      api('/api/runs?station_id=' + stationId),
      api('/api/correlation?' + query),
    ]);
    if (token !== state.readToken) return;
    state.series = {data, range, stationId};
    renderSeries(data, latest, runs, range);
    renderCorrelation(correlation, range);
    for (const button of document.querySelectorAll('[data-interval]')) {
      button.setAttribute('aria-pressed', button.dataset.interval === data.interval);
    }
  } finally {
    if (token === state.readToken) {
      state.reading = false;
      $('loading').hidden = true;
      updateActions();
    }
  }
}

function drawChart() {
  const chart = $('chart');
  const data = state.series?.data;
  chart.replaceChildren();
  const hint = matchMedia('(pointer: coarse)').matches
    ? 'Vuốt ngang để xem biểu đồ. Chạm một điểm để xem giá trị.'
    : 'Giờ thiếu được để trống. Di chuột lên biểu đồ để xem giá trị.';
  $('tip').textContent = hint;
  if (!data?.points.length) {
    chart.append(node('p', data ? 'Không có giờ hoàn tất trong khoảng đã chọn.' : 'Đang đọc biểu đồ…', 'placeholder'));
    return;
  }

  const enabled = [...document.querySelectorAll('[data-metric]:checked')].map(input => input.dataset.metric);
  if (!enabled.some(code => data.points.some(point => point[code] != null))) {
    chart.append(node('p', 'Không có giá trị hợp lệ cho các chỉ số đang chọn.', 'placeholder'));
    return;
  }

  const points = data.points;
  const width = 1000, height = 285, left = 53, right = 866, top = 26, bottom = 251;
  const namespace = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(namespace, 'svg');
  svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', 'Xu hướng nhiệt độ, độ ẩm và PM2.5');
  chart.append(svg);

  function draw(tag, attributes, label) {
    const element = document.createElementNS(namespace, tag);
    for (const [attribute, value] of Object.entries(attributes)) element.setAttribute(attribute, value);
    if (label !== undefined) element.textContent = label;
    svg.append(element);
    return element;
  }

  const x = index => points.length === 1 ? (left + right) / 2 : left + (right - left) * index / (points.length - 1);
  for (let i = 0; i <= 4; i++) {
    const y = top + (bottom - top) * i / 4;
    draw('line', {x1: left, x2: right, y1: y, y2: y, stroke: 'var(--border)'});
  }

  for (const code of enabled) {
    const values = points.map(point => point[code]).filter(value => value != null);
    if (!values.length) continue;
    const {color, unit} = metrics[code];
    let min = Math.min(...values);
    let max = Math.max(...values);
    if (code === 'rh') [min, max] = [0, 100];
    else {
      const padding = min === max ? 1 : (max - min) * 0.1;
      min -= padding;
      max += padding;
    }
    const y = value => bottom - (value - min) / (max - min) * (bottom - top);
    let path = '';
    points.forEach((point, index) => {
      const value = point[code];
      if (value == null) return;
      const prev = points[index - 1]?.[code];
      const next = points[index + 1]?.[code];
      path += `${prev == null ? 'M' : 'L'}${x(index).toFixed(2)},${y(value).toFixed(2)} `;
      if (points.length < 90 || (prev == null && next == null)) {
        draw('circle', {cx: x(index), cy: y(value), r: 2.1, fill: color});
      }
    });
    draw('path', {
      d: path, fill: 'none', stroke: color, 'stroke-width': code === 'temp' ? 3 : 2,
      'stroke-dasharray': code === 'pm25' ? '7 4' : 'none',
      'stroke-linecap': 'round',
    });
    const axis = code === 'temp' ? left - 9 : code === 'rh' ? right + 9 : right + 68;
    const attrs = {x: axis, fill: color, 'font-size': 11, 'text-anchor': code === 'temp' ? 'end' : 'start'};
    draw('text', {...attrs, y: 15}, unit);
    for (let i = 0; i <= 4; i++) {
      draw('text', {...attrs, y: top + (bottom - top) * i / 4 + 4}, fmt(max - (max - min) * i / 4));
    }
  }

  const tickCount = Math.min(5, points.length);
  for (let i = 0; i < tickCount; i++) {
    const index = tickCount === 1 ? 0 : Math.round(i * (points.length - 1) / (tickCount - 1));
    draw('text', {x: x(index), y: bottom + 22, fill: 'var(--muted)', 'font-size': 11, 'text-anchor': 'middle'},
      localTime(points[index].time));
  }
  const cursor = draw('line', {y1: top, y2: bottom, stroke: 'var(--muted)', 'stroke-dasharray': '3 3', visibility: 'hidden'});
  function updateTooltip(event) {
    const rect = svg.getBoundingClientRect();
    const position = (event.clientX - rect.left) * width / rect.width;
    const index = Math.max(0, Math.min(points.length - 1, Math.round((position - left) / (right - left) * (points.length - 1))));
    cursor.setAttribute('x1', x(index));
    cursor.setAttribute('x2', x(index));
    cursor.setAttribute('visibility', 'visible');
    const point = points[index];
    const time = point.time.includes('T') ? localTime(point.time) + ' · ' + point.time : point.time;
    $('tip').textContent = [time, ...enabled.map(code =>
      `${metrics[code].name}: ${fmt(point[code])} ${metrics[code].unit}`
    )].join(' · ');
  }
  svg.addEventListener('pointermove', updateTooltip);
  svg.addEventListener('pointerdown', updateTooltip);
  svg.addEventListener('pointerleave', () => cursor.setAttribute('visibility', 'hidden'));
}

function correlationCard(name, item) {
  const r = item.r == null ? '—' : item.r.toFixed(3);
  const p = item.p_value == null ? '—' : (item.p_value < 0.001 ? '<0.001' : item.p_value.toFixed(4));
  const card = node('article', '', 'correlation-card');
  card.append(node('h3', name), node('strong', 'r = ' + r));
  card.append(node('p', `Mức ${item.level} · ${item.direction} · p = ${p} · n = ${item.n}`));
  return card;
}

function drawScatter(containerId, points, xCode, yCode, xName, yName, xUnit, yUnit) {
  const container = $(containerId);
  container.replaceChildren();
  const data = points.filter(point => point[xCode] != null && point[yCode] != null);
  if (!data.length) {
    container.append(node('p', 'Chưa có dữ liệu ghép đôi hợp lệ.', 'placeholder'));
    return;
  }

  const width = 460, height = 220, left = 58, right = 438, top = 20, bottom = 188;
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', `${xName} – ${yName}`);
  container.append(svg);
  const draw = (tag, attrs, text) => {
    const element = document.createElementNS('http://www.w3.org/2000/svg', tag);
    Object.entries(attrs).forEach(([key, value]) => element.setAttribute(key, value));
    if (text != null) element.textContent = text;
    svg.append(element);
  };

  let xMin = Math.min(...data.map(point => point[xCode])), xMax = Math.max(...data.map(point => point[xCode]));
  let yMin = Math.min(...data.map(point => point[yCode])), yMax = Math.max(...data.map(point => point[yCode]));
  const xPad = (xMax - xMin) * 0.08 || 1;
  const yPad = (yMax - yMin) * 0.08 || 1;
  xMin -= xPad; xMax += xPad; yMin -= yPad; yMax += yPad;
  const sx = value => left + (value - xMin) / (xMax - xMin) * (right - left);
  const sy = value => bottom - (value - yMin) / (yMax - yMin) * (bottom - top);

  for (let i = 0; i <= 4; i++) {
    const y = top + (bottom - top) * i / 4;
    const x = left + (right - left) * i / 4;
    draw('line', {x1: left, x2: right, y1: y, y2: y, stroke: 'var(--border)'});
    draw('line', {x1: x, x2: x, y1: top, y2: bottom, stroke: 'var(--border)'});
  }
  draw('line', {x1: left, x2: right, y1: bottom, y2: bottom, stroke: 'var(--muted)'});
  draw('line', {x1: left, x2: left, y1: top, y2: bottom, stroke: 'var(--muted)'});

  for (let i = 0; i <= 4; i++) {
    const xv = xMin + (xMax - xMin) * i / 4;
    const yv = yMax - (yMax - yMin) * i / 4;
    draw('text', {x: sx(xv), y: bottom + 18, fill: 'var(--muted)', 'font-size': 9, 'text-anchor': 'middle'}, xv.toFixed(1));
    draw('text', {x: left - 7, y: sy(yv) + 3, fill: 'var(--muted)', 'font-size': 9, 'text-anchor': 'end'}, yv.toFixed(1));
  }
  draw('text', {x: (left + right) / 2, y: height - 2, fill: 'var(--text)', 'font-size': 10, 'text-anchor': 'middle'}, `${xName} (${xUnit})`);
  draw('text', {x: 13, y: (top + bottom) / 2, fill: 'var(--text)', 'font-size': 10, 'text-anchor': 'middle', transform: `rotate(-90,13,${(top + bottom) / 2})`}, `${yName} (${yUnit})`);

  for (const point of data) {
    draw('circle', {cx: sx(point[xCode]), cy: sy(point[yCode]), r: 3,
      fill: point.pm25_source === 'openaq' ? 'var(--pm25)' : 'var(--muted)', opacity: 0.72});
  }
}

function renderCorrelation(data, range) {
  $('correlation-range').textContent = `${range.start_date} – ${range.end_date} · n = ${data.n}`;
  $('correlation-cards').replaceChildren(
    correlationCard('Nhiệt độ – PM2.5', data.correlations.temp_pm25),
    correlationCard('Độ ẩm – PM2.5', data.correlations.rh_pm25),
    correlationCard('Nhiệt độ – Độ ẩm', data.correlations.temp_rh),
  );
  const warning = $('correlation-warning');
  const limited = Object.values(data.correlations).some(item => item.insufficient_data);
  warning.hidden = data.status === 'ok' && !limited;
  warning.className = 'notice' + (data.status !== 'ok' ? ' error' : '');
  warning.textContent = data.status !== 'ok'
    ? data.message
    : 'Một số cặp có ít hơn 30 giờ ghép đôi; kết quả nên dùng như tín hiệu sơ bộ.';

  drawScatter('corr-temp-pm25', data.points, 'temp', 'pm25', 'Nhiệt độ', 'PM2.5', '°C', 'µg/m³');
  drawScatter('corr-rh-pm25', data.points, 'rh', 'pm25', 'Độ ẩm', 'PM2.5', '%', 'µg/m³');
  const sourceText = Object.entries(data.source_counts).map(([source, count]) =>
    `${source === 'openaq' ? 'OpenAQ' : source.includes('fallback') ? 'Open-Meteo fallback' : source}: ${count} giờ`).join(' · ');
  $('correlation-note').textContent = data.n
    ? `PM2.5: ${sourceText || 'nguồn chưa xác định'}. Pearson đo quan hệ tuyến tính, không chứng minh nhân quả.`
    : 'Chưa đủ dữ liệu để đánh giá tương quan.';
}

$('station-filters').addEventListener('submit', event => {
  event.preventDefault();
  reportErrors(() => loadStations(1, {
    ...readRange('filter-start', 'filter-end'), q: $('search').value,
    timezone_name: $('zone').value, featured_only: $('featured-only').checked,
  }), 'catalogue-message');
});
$('prev').addEventListener('click', () => reportErrors(() => loadStations(state.page - 1), 'catalogue-message'));
$('next').addEventListener('click', () => reportErrors(() => loadStations(state.page + 1), 'catalogue-message'));
$('page-size').addEventListener('change', () => {
  const selectedSize = Number($('page-size').value);
  if (!pageSizes.includes(selectedSize)) return;
  state.pageSize = selectedSize;
  reportErrors(() => loadStations(1), 'catalogue-message');
});
$('catalog-form').addEventListener('submit', event => {
  event.preventDefault();
  reportErrors(async () => {
    $('catalog').disabled = true;
    notice('catalog-status', 'Đang tải danh mục…');
    try {
      const page = Number($('source-page').value);
      const result = await api('/api/catalog', {iso: $('iso').value.toUpperCase(), page});
      notice('catalog-status', `Đã nhập ${result.imported} trạm, bỏ qua ${result.skipped || 0}. ` +
        (result.has_more ? 'Còn trang tiếp theo.' : 'Đã hết trang của truy vấn này.'));
      if (result.has_more) $('source-page').value = page + 1;
      await loadStations();
    } finally {
      $('catalog').disabled = false;
    }
  }, 'catalog-status');
});
$('detail-filters').addEventListener('submit', event => {
  event.preventDefault();
  reportErrors(() => {
    const range = readRange('start', 'end');
    if (state.detailRange && range.start_date === state.detailRange.start_date && range.end_date === state.detailRange.end_date) {
      return;
    }
    state.pendingRange = range;
    return loadData().then(() => {
      state.pendingRange = null;
    }).catch(() => {
      setDetailRange(state.detailRange);
      state.pendingRange = null;
      throw new Error('Khoảng ngày không hợp lệ, đã khôi phục khoảng trước.');
    });
  }, 'message');
});
for (const button of document.querySelectorAll('[data-days]')) {
  button.addEventListener('click', () => reportErrors(() => {
    setDetailRange(quickRange(Number(button.dataset.days), state.station.timezone));
    return loadData();
  }, 'message'));
}
for (const button of document.querySelectorAll('[data-interval]')) {
  button.addEventListener('click', () => reportErrors(() => {
    state.interval = button.dataset.interval;
    return loadData();
  }, 'message'));
}
for (const input of document.querySelectorAll('[data-metric]')) input.addEventListener('change', drawChart);
$('refresh').addEventListener('click', () => reportErrors(refreshData, 'message'));
$('export').addEventListener('click', exportCsv);
$('schedule-start').addEventListener('click', () => reportErrors(async () => {
  await api('/api/schedule', {station_id: state.station.id});
  await loadSchedule();
}, 'message'));
$('schedule-stop').addEventListener('click', () => reportErrors(async () => {
  await api('/api/schedule', {station_id: null});
  await loadSchedule();
}, 'message'));
$('rebuild-featured').addEventListener('click', () => {
  if (!window.confirm('Tạo backup và thu gọn database còn tối đa 50 trạm? Dữ liệu của trạm bị loại sẽ bị xóa.')) return;
  reportErrors(async () => {
    $('rebuild-featured').disabled = true;
    notice('featured-status', 'Đang tạo backup và rebuild danh mục 50 trạm…');
    try {
      const result = await api('/api/catalog/rebuild-featured', {});
      notice('featured-status', `Đã chọn ${result.selected}/${result.target} trạm. Backup: ${result.backup}`, 'success');
      await loadStations(1);
    } finally {
      $('rebuild-featured').disabled = false;
    }
  }, 'featured-status');
});
let lastKnownRun = null;

async function checkScheduleAndReload() {
  if (document.hidden || $('dashboard').hidden || !state.station) return;
  try {
    const schedule = await api('/api/schedule');
    if (schedule.last_run && schedule.last_run !== lastKnownRun) {
      lastKnownRun = schedule.last_run;
      if (schedule.last_status === 'success' || schedule.last_status === 'partial') {
        await loadData();
      }
    }
    loadSchedule();
  } catch {
    // Ignore errors in background check
  }
}

setInterval(checkScheduleAndReload, 30000);
const systemTheme = window.matchMedia('(prefers-color-scheme: dark)');
const sidebarToggle = $('sidebar-toggle');
function setSidebarCollapsed(collapsed) {
  document.body.classList.toggle('sidebar-collapsed', collapsed);
  $('sidebar').classList.toggle('is-collapsed', collapsed);
  sidebarToggle.setAttribute('aria-expanded', String(!collapsed));
  sidebarToggle.setAttribute('aria-label', collapsed ? 'Mở rộng thanh bên' : 'Thu gọn thanh bên');
  sidebarToggle.title = collapsed ? 'Mở rộng thanh bên' : 'Thu gọn thanh bên';
  try { localStorage.setItem('weather-air-sidebar-collapsed', String(collapsed)); } catch {}
}
try { setSidebarCollapsed(localStorage.getItem('weather-air-sidebar-collapsed') === 'true'); } catch {}
sidebarToggle.addEventListener('click', () => {
  setSidebarCollapsed(!document.body.classList.contains('sidebar-collapsed'));
});
let chosenTheme;
try { chosenTheme = localStorage.getItem('weather-air-theme'); } catch {}
function applyTheme() {
  const dark = chosenTheme ? chosenTheme === 'dark' : systemTheme.matches;
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  $('theme-toggle').setAttribute('aria-pressed', String(dark));
}
$('theme-toggle').addEventListener('click', () => {
  chosenTheme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  try { localStorage.setItem('weather-air-theme', chosenTheme); } catch {}
  applyTheme();
});
systemTheme.addEventListener('change', applyTheme);
applyTheme();
window.addEventListener('hashchange', route);

reportErrors(async () => {
  const range = quickRange(7);
  $('filter-start').value = range.start_date;
  $('filter-end').value = range.end_date;
  state.filters = {...range, q: '', timezone_name: '', featured_only: true};
  const health = await api('/api/health');
  state.mode = health.mode;
  const demo = health.mode === 'demo';
  $('mode').textContent = demo ? 'Dữ liệu mẫu' : 'Nguồn thật';
  $('mode').classList.add(demo ? 'demo' : 'live');
  if (!demo && !health.key_configured) {
    notice('global', 'OpenAQ chưa được cấu hình. Bạn vẫn có thể xem dữ liệu đã lưu.');
  }
  await loadStations();
  route();
}, 'global');

async function refreshData() {
  const station = state.station;
  setDetailRange(readRange('start', 'end'));
  state.refreshing = true;
  updateActions();
  notice('message', 'Đang cập nhật dữ liệu. Khoảng dài có thể mất vài phút.');
  try {
    const result = await api('/api/refresh', {...state.detailRange, station_id: station.id});
    if (state.station.id !== station.id) return;
    await loadData();
    if (state.station.id !== station.id) return;
    const labels = {success: 'Thành công', partial: 'Thành công một phần', error: 'Thất bại'};
    const sources = result.sources.map(source =>
      `${sourceNames[source.source]}: ${labels[source.status] || source.status}` +
      (source.errors.length ? ' · ' + source.errors.join(' / ') : '')
    );
    notice('message', ['Kết quả cập nhật', ...sources].join('\n'), result.status === 'success' ? 'success' : 'error');
    await reportErrors(() => loadStations(state.page), 'catalogue-message');
  } finally {
    state.refreshing = false;
    updateActions();
  }
}

function exportCsv() {
  const series = state.series;
  if (!series?.data.points.length || state.reading) return;
  const {data, stationId, range} = series;
  const periodLabel = {hour: 'Thời điểm (UTC)', day: 'Ngày địa phương', month: 'Tháng địa phương'};
  const headings = [periodLabel[data.interval], 'Nhiệt độ (°C)', 'Độ ẩm (%)', 'PM2.5 (µg/m³)'];
  const rows = data.points.map(point => [point.time, point.temp ?? '', point.rh ?? '', point.pm25 ?? '']);
  const csv = [headings, ...rows].map(row => row.join(',')).join('\r\n');
  const url = URL.createObjectURL(new Blob(['\uFEFF', csv], {type: 'text/csv;charset=utf-8;'}));
  const link = document.createElement('a');
  link.href = url;
  link.download = `tram-${stationId}-${data.interval}-${range.start_date}-${range.end_date}.csv`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function loadSchedule() {
  const schedule = await api('/api/schedule');
  const clock = timestamp => new Date(timestamp).toLocaleString('vi-VN');
  $('schedule-status').textContent = schedule.station_id === null
    ? 'Tự động đang tắt. Lịch chỉ hoạt động khi backend chạy.'
    : `Trạm ID ${schedule.station_id} · Lần tới ${clock(schedule.next_run)}` +
      (schedule.last_run ? ` · Lần trước ${clock(schedule.last_run)} (${schedule.last_status})` : '') +
      (schedule.last_error ? ` · ${schedule.last_error}` : '');
}
