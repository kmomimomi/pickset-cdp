"use strict";

// ---------------------------------------------------------------- 定数

const SET_KINDS = {
  intersect: "すべて満たす（積集合）",
  union: "いずれか満たす（和集合）",
  except: "先頭から残りを除く（差集合）",
  attribute_subsegment: "属性で絞る",
  aggregate_subsegment: "行動を集計して絞る",
};
const COMBINATORS = ["intersect", "union", "except"];

const OP_LABELS = {
  eq: "＝", ne: "≠", in: "いずれか", not_in: "いずれでもない",
  is_null: "NULL", is_not_null: "NULL でない", is_empty: "空文字", is_not_empty: "空文字でない",
  lt: "＜", lte: "≦", gt: "＞", gte: "≧", like: "LIKE", ilike: "ILIKE（大小無視）",
};
const VALUELESS_OPS = ["is_null", "is_not_null", "is_empty", "is_not_empty"];
const ORDERED_TYPES = ["Integer", "Decimal", "Float", "Date", "Time", "DateTime", "DateTimeTz", "String"];
const NUMERIC_TYPES = ["Integer", "Decimal", "Float"];
const DATE_TYPES = ["Date", "DateTime", "DateTimeTz"];
const HAVING_OPS = ["eq", "ne", "lt", "lte", "gt", "gte"];

function opsFor(datatype) {
  const ops = ["eq", "ne", "in", "not_in", "is_null", "is_not_null"];
  if (datatype === "String") ops.push("is_empty", "is_not_empty");
  if (ORDERED_TYPES.includes(datatype)) ops.push("lt", "lte", "gt", "gte");
  if (datatype === "String") ops.push("like", "ilike");
  return ops;
}

// ---------------------------------------------------------------- 状態

const state = {
  model: null,
  builder: { doc: null, codeView: "yaml", last: null },
  chat: { messages: [], yaml: null, last: null, codeView: "yaml", busy: false },
  run: { selected: null, unsaved: null },
};

// ---------------------------------------------------------------- 共通

async function api(path, options = {}) {
  const init = { method: options.method || "GET", headers: {} };
  if (options.body !== undefined) {
    init.body = JSON.stringify(options.body);
    init.headers["Content-Type"] = "application/json";
  }
  const response = await fetch(path, init);
  return response.json();
}

function h(tag, attrs = {}, ...children) {
  const element = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith("on")) element.addEventListener(key.slice(2), value);
    else if (key === "class") element.className = value;
    else if (key === "value") element.value = value;
    else element.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    element.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return element;
}

function select(options, current, onChange, attrs = {}) {
  const element = h("select", { ...attrs, onchange: (e) => onChange(e.target.value) });
  for (const option of options) {
    if (option.group) {
      const group = h("optgroup", { label: option.group });
      for (const child of option.options) group.append(h("option", { value: child.value }, child.label));
      element.append(group);
    } else {
      element.append(h("option", { value: option.value }, option.label));
    }
  }
  element.value = current ?? "";
  return element;
}

function toast(message) {
  const element = document.getElementById("toast");
  element.textContent = message;
  element.classList.add("show");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => element.classList.remove("show"), 2200);
}

function debounce(fn, wait) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), wait);
  };
}

const clone = (value) => JSON.parse(JSON.stringify(value));
const formatNumber = (n) => n.toLocaleString("ja-JP");
const percent = (n, total) => (total ? ((n / total) * 100).toFixed(1) : "0.0");

function switchTab(name) {
  document.querySelectorAll(".tabs button").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.id === `tab-${name}`));
  if (name === "run") renderSegmentList();
}

// ---------------------------------------------------------------- モデル

function dataset(id) {
  return state.model.datasets.find((d) => d.id === id);
}

function populationId() {
  return state.builder.doc?.segment.population ?? state.model.datasets.find((d) => d.population_key).id;
}

// 起点から書けるフィールドの一覧。起点の列は修飾なし、それ以外は「id.field」。
// 到達できるかどうかはコンパイラが検査するので、ここでは全データセットを出す。
function fieldOptions(origin) {
  const groups = [];
  const own = dataset(origin);
  groups.push({ group: `${own.id}（起点）`, options: own.fields.map((f) => ({ value: f.name, label: f.name })) });
  for (const other of state.model.datasets) {
    if (other.id === origin) continue;
    groups.push({
      group: other.id,
      options: other.fields.map((f) => ({ value: `${other.id}.${f.name}`, label: `${other.id}.${f.name}` })),
    });
  }
  return groups;
}

function resolveField(origin, reference) {
  const [datasetId, fieldName] = reference.includes(".") ? reference.split(".") : [origin, reference];
  const owner = dataset(datasetId);
  const field = owner?.fields.find((f) => f.name === fieldName);
  return field ? { datasetId, field } : null;
}

function datatypeOf(origin, reference) {
  return resolveField(origin, reference)?.field.datatype ?? "String";
}

function sampleValuesOf(origin, reference) {
  const resolved = resolveField(origin, reference);
  if (!resolved) return [];
  return state.model.sample_values[`${resolved.datasetId}.${resolved.field.name}`] ?? [];
}

function metricsFor(datasetId) {
  return state.model.metrics.filter((m) => m.dataset === datasetId);
}

// ---------------------------------------------------------------- 既定のノード

function defaultPredicate(origin) {
  const fields = dataset(origin).fields.filter((f) => f.name !== dataset(origin).population_key);
  const field = fields[0] ?? dataset(origin).fields[0];
  return { kind: "predicate", field: field.name, op: "eq", value: defaultScalar(field.datatype, sampleValuesOf(origin, field.name)) };
}

function defaultScalar(datatype, samples = []) {
  if (NUMERIC_TYPES.includes(datatype)) return 0;
  if (DATE_TYPES.includes(datatype)) return { kind: "relative_date", offset: -30, unit: "day" };
  if (datatype === "Boolean") return true;
  return samples.find((v) => v !== "") ?? "";
}

function defaultAttribute() {
  return { kind: "attribute_subsegment", where: defaultPredicate(populationId()) };
}

function defaultAggregate() {
  const candidates = state.model.datasets.filter((d) => d.id !== populationId() && metricsFor(d.id).length);
  const datasetId = candidates[0].id;
  return { kind: "aggregate_subsegment", dataset: datasetId, having: defaultHaving(datasetId) };
}

function defaultHaving(datasetId) {
  const metric = metricsFor(datasetId)[0];
  if (!metric) return { kind: "sql", expression: "COUNT(*) >= 1" };
  return { kind: "metric", name: metric.name, op: "gte", value: defaultScalar(metric.datatype) === 0 ? 1 : defaultScalar(metric.datatype) };
}

function newDocument() {
  const population = state.model.datasets.find((d) => d.population_key).id;
  return {
    version: "0.0.1",
    segment: { name: "新しいセグメント", population, set_expression: null },
  };
}

// ---------------------------------------------------------------- ビルダー

const compileBuilder = debounce(async () => {
  const result = await api("/api/count", { method: "POST", body: { segment: state.builder.doc } });
  state.builder.last = result;
  renderBuilderPreview();
}, 300);

// structural が true のときだけツリーを描き直す。文字入力のたびに描き直すとフォーカスが外れるため。
function builderChanged(structural) {
  if (structural) renderTree();
  compileBuilder();
}

function loadIntoBuilder(doc, file = "") {
  state.builder.doc = clone(doc);
  document.getElementById("segment-name").value = doc.segment.name ?? "";
  document.getElementById("segment-population").value = doc.segment.population;
  document.getElementById("builder-file").value = file || doc.segment.name || "";
  builderChanged(true);
}

function renderTree() {
  const container = document.getElementById("tree");
  container.replaceChildren();
  const segment = state.builder.doc.segment;
  if (!segment.set_expression) {
    container.append(
      h("div", { class: "muted" }, "最初の条件を選んでください。"),
      h("div", { class: "add-row" },
        h("button", { onclick: () => { segment.set_expression = defaultAttribute(); builderChanged(true); } }, "+ 属性で絞る"),
        h("button", { onclick: () => { segment.set_expression = defaultAggregate(); builderChanged(true); } }, "+ 行動を集計して絞る"),
        h("button", { onclick: () => { segment.set_expression = { kind: "intersect", nodes: [defaultAttribute(), defaultAggregate()] }; builderChanged(true); } }, "+ 組み合わせ"),
      ),
    );
    return;
  }
  container.append(renderSetNode(segment.set_expression, (next) => { segment.set_expression = next; }, null));
}

function changeSetKind(node, kind) {
  if (COMBINATORS.includes(node.kind) && COMBINATORS.includes(kind)) return { kind, nodes: node.nodes };
  if (COMBINATORS.includes(kind)) return { kind, nodes: [node, defaultAttribute()] };
  if (COMBINATORS.includes(node.kind)) return node.nodes.find((n) => n.kind === kind) ?? (kind === "attribute_subsegment" ? defaultAttribute() : defaultAggregate());
  return kind === "attribute_subsegment" ? defaultAttribute() : defaultAggregate();
}

function renderSetNode(node, replace, remove, label) {
  const cls = COMBINATORS.includes(node.kind) ? "set" : node.kind === "attribute_subsegment" ? "attr" : "agg";
  const head = h("div", { class: "node-head" },
    label ? h("span", { class: "datatype" }, label) : null,
    select(Object.entries(SET_KINDS).map(([value, text]) => ({ value, label: text })), node.kind,
      (kind) => { replace(changeSetKind(node, kind)); builderChanged(true); }, { class: "kind-select" }),
    remove ? h("button", { class: "icon delete", title: "削除", onclick: () => { remove(); builderChanged(true); } }, "✕") : null,
  );
  const element = h("div", { class: `node ${cls}` }, head);

  if (COMBINATORS.includes(node.kind)) {
    const children = h("div", { class: "children" });
    node.nodes.forEach((child, index) => {
      const removeChild = () => {
        if (node.nodes.length > 2) node.nodes.splice(index, 1);
        else replace(node.nodes[1 - index]);
      };
      const childLabel = node.kind === "except" ? (index === 0 ? "対象" : "除外") : null;
      children.append(renderSetNode(child, (next) => { node.nodes[index] = next; }, removeChild, childLabel));
    });
    children.append(h("div", { class: "add-row" },
      h("button", { onclick: () => { node.nodes.push(defaultAttribute()); builderChanged(true); } }, "+ 属性で絞る"),
      h("button", { onclick: () => { node.nodes.push(defaultAggregate()); builderChanged(true); } }, "+ 行動を集計して絞る"),
      h("button", { onclick: () => { node.nodes.push({ kind: "union", nodes: [defaultAttribute(), defaultAttribute()] }); builderChanged(true); } }, "+ 組み合わせ"),
    ));
    element.append(children);
  } else if (node.kind === "attribute_subsegment") {
    const origin = populationId();
    element.append(
      h("div", { class: "section-label" }, `${origin} の列、または関係を辿った先の列で絞る`),
      renderPredicate(node.where, origin, (next) => { node.where = next; }, null, false),
    );
  } else {
    element.append(renderAggregateBody(node));
  }
  return element;
}

function renderAggregateBody(node) {
  const body = h("div");
  const datasetOptions = state.model.datasets
    .filter((d) => d.id !== populationId())
    .map((d) => ({ value: d.id, label: `${d.id}（メトリック ${metricsFor(d.id).length} 個）` }));
  body.append(h("div", { class: "pred-row" },
    h("span", { class: "section-label" }, "集計するデータ"),
    select(datasetOptions, node.dataset, (value) => {
      node.dataset = value;
      delete node.where;
      node.having = defaultHaving(value);
      builderChanged(true);
    }),
  ));

  // where は任意。並びを kind, dataset, where, having に保つため、追加時に組み直す。
  const whereLabel = h("div", { class: "section-label" }, "集計する行の条件");
  if (node.where) {
    whereLabel.append(h("button", { class: "icon", title: "行の条件を外す", onclick: () => { delete node.where; builderChanged(true); } }, "✕"));
    body.append(whereLabel, renderPredicate(node.where, node.dataset, (next) => { node.where = next; }, null, false));
  } else {
    body.append(whereLabel, h("div", { class: "add-row" }, h("button", {
      onclick: () => {
        const having = node.having;
        delete node.having;
        node.where = defaultPredicate(node.dataset);
        node.having = having;
        builderChanged(true);
      },
    }, "+ 行の条件を追加（例: 直近90日）")));
  }

  body.append(h("div", { class: "section-label" }, "集計結果の条件"), renderHaving(node));
  return body;
}

function renderHaving(node) {
  const having = node.having;
  const kindSelect = select([{ value: "metric", label: "メトリック" }, { value: "sql", label: "SQL" }], having.kind, (kind) => {
    node.having = kind === "metric" ? defaultHaving(node.dataset) : { kind: "sql", expression: "COUNT(*) >= 1" };
    builderChanged(true);
  }, { class: "value-kind" });

  if (having.kind === "sql") {
    return h("div", {},
      h("div", { class: "pred-row" }, kindSelect, h("span", { class: "muted" }, "列は {{ 列名 }} と書く")),
      h("textarea", { class: "sql-input", rows: 2, value: having.expression, oninput: (e) => { having.expression = e.target.value; builderChanged(false); } }),
    );
  }

  const metrics = metricsFor(node.dataset);
  if (!metrics.length) {
    return h("div", { class: "pred-row" }, kindSelect, h("span", { class: "muted" }, "このデータセットにはメトリックが無い。SQL で書く"));
  }
  const metric = metrics.find((m) => m.name === having.name) ?? metrics[0];
  const row = h("div", { class: "pred-row" },
    kindSelect,
    select(metrics.map((m) => ({ value: m.name, label: m.name })), metric.name, (name) => {
      having.name = name;
      const chosen = metrics.find((m) => m.name === name);
      having.value = DATE_TYPES.includes(chosen.datatype) ? { kind: "relative_date", offset: -30, unit: "day" } : 1;
      builderChanged(true);
    }, { title: metric.expression }),
    h("span", { class: "datatype", title: metric.expression }, metric.expression),
    select(HAVING_OPS.map((op) => ({ value: op, label: OP_LABELS[op] })), having.op, (op) => { having.op = op; builderChanged(false); }, { class: "op-select" }),
  );
  renderValueEditor(row, having, metric.datatype, node.dataset, false);
  return row;
}

// inGroup が false のとき（where の直下や NOT の中）は、AND / OR でまとめるボタンを出す。
function renderPredicate(node, origin, replace, remove, inGroup) {
  const removeButton = remove ? h("button", { class: "icon", title: "削除", onclick: () => { remove(); builderChanged(true); } }, "✕") : null;

  if (node.kind === "and" || node.kind === "or") {
    const group = h("div", { class: "pred-group" });
    group.append(h("div", { class: "pred-head" },
      select([{ value: "and", label: "すべて満たす（AND）" }, { value: "or", label: "いずれか満たす（OR）" }], node.kind,
        (kind) => { node.kind = kind; builderChanged(true); }),
      removeButton,
    ));
    node.nodes.forEach((child, index) => {
      const removeChild = () => {
        if (node.nodes.length > 2) node.nodes.splice(index, 1);
        else replace(node.nodes[1 - index]);
      };
      group.append(renderPredicate(child, origin, (next) => { node.nodes[index] = next; }, removeChild, true));
    });
    group.append(predicateAddRow(origin, (child) => { node.nodes.push(child); builderChanged(true); }));
    return group;
  }

  if (node.kind === "not") {
    return h("div", { class: "pred-group" },
      h("div", { class: "pred-head" }, h("select", { disabled: true }, h("option", {}, "NOT（否定）")), removeButton),
      renderPredicate(node.node, origin, (next) => { node.node = next; }, () => replace(node.node), false),
    );
  }

  let element;
  if (node.kind === "sql") {
    element = h("div", {},
      h("div", { class: "pred-row" }, h("span", { class: "datatype" }, "SQL"), h("span", { class: "muted" }, "列は {{ 列名 }} か {{ データセット.列名 }} と書く"), removeButton),
      h("textarea", { class: "sql-input", rows: 2, value: node.expression, oninput: (e) => { node.expression = e.target.value; builderChanged(false); } }),
    );
  } else {
    element = renderPredicateRow(node, origin, removeButton);
  }
  if (inGroup) return element;

  const wrap = (kind) => () => { replace({ kind, nodes: [node, defaultPredicate(origin)] }); builderChanged(true); };
  return h("div", {}, element, h("div", { class: "add-row" },
    h("button", { onclick: wrap("and") }, "+ AND 条件"),
    h("button", { onclick: wrap("or") }, "+ OR 条件"),
    h("button", { onclick: () => { replace({ kind: "not", node }); builderChanged(true); } }, "NOT で囲む"),
  ));
}

function predicateAddRow(origin, push) {
  return h("div", { class: "add-row" },
    h("button", { onclick: () => push(defaultPredicate(origin)) }, "+ 条件"),
    h("button", { onclick: () => push({ kind: "or", nodes: [defaultPredicate(origin), defaultPredicate(origin)] }) }, "+ グループ"),
    h("button", { onclick: () => push({ kind: "not", node: defaultPredicate(origin) }) }, "+ NOT"),
    h("button", { onclick: () => push({ kind: "sql", expression: "{{ " + dataset(origin).fields[0].name + " }} IS NOT NULL" }) }, "+ SQL"),
  );
}

function renderPredicateRow(node, origin, removeButton) {
  const datatype = datatypeOf(origin, node.field);
  const row = h("div", { class: "pred-row" },
    select(fieldOptions(origin), node.field, (field) => {
      node.field = field;
      const nextType = datatypeOf(origin, field);
      if (!opsFor(nextType).includes(node.op)) node.op = "eq";
      if (!VALUELESS_OPS.includes(node.op)) node.value = node.op.endsWith("in") && Array.isArray(node.value) ? [] : defaultScalar(nextType, sampleValuesOf(origin, field));
      builderChanged(true);
    }, { class: "field-select" }),
    h("span", { class: "datatype" }, datatype),
    select(opsFor(datatype).map((op) => ({ value: op, label: OP_LABELS[op] })), node.op, (op) => {
      const wasList = ["in", "not_in"].includes(node.op);
      const isList = ["in", "not_in"].includes(op);
      node.op = op;
      if (VALUELESS_OPS.includes(op)) delete node.value;
      else if (isList && !wasList) node.value = node.value !== undefined && typeof node.value !== "object" ? [node.value] : [];
      else if (!isList && (wasList || node.value === undefined)) node.value = defaultScalar(datatype, sampleValuesOf(origin, node.field));
      builderChanged(true);
    }, { class: "op-select" }),
  );
  if (!VALUELESS_OPS.includes(node.op)) renderValueEditor(row, node, datatype, origin, ["in", "not_in"].includes(node.op));
  if (removeButton) row.append(removeButton);
  return row;
}

function parseScalar(text, datatype) {
  if (NUMERIC_TYPES.includes(datatype)) {
    const number = Number(text);
    return text.trim() === "" || Number.isNaN(number) ? text : number;
  }
  if (datatype === "Boolean") return text === "true";
  return text;
}

// 値の入力欄。スカラー、相対日付、別の列、リストを切り替える。
function renderValueEditor(row, node, datatype, origin, isList) {
  const samples = node.field ? sampleValuesOf(origin, node.field) : [];
  if (isList) {
    const current = Array.isArray(node.value) ? node.value.join(", ") : "";
    row.append(h("input", {
      class: "list-input", type: "text", value: current, placeholder: samples.slice(0, 3).join(", ") || "カンマ区切り",
      oninput: (e) => {
        node.value = e.target.value.split(/[,、]/).map((s) => s.trim()).filter(Boolean).map((s) => parseScalar(s, datatype));
        builderChanged(false);
      },
    }));
    return;
  }

  const value = node.value;
  const valueKind = value && typeof value === "object" ? value.kind : "scalar";
  const kinds = [{ value: "scalar", label: "値" }];
  if (DATE_TYPES.includes(datatype)) kinds.push({ value: "relative_date", label: "今日から" });
  if (node.kind === "predicate") kinds.push({ value: "field", label: "別の列" });
  if (kinds.length > 1) {
    row.append(select(kinds, valueKind, (kind) => {
      if (kind === "relative_date") node.value = { kind: "relative_date", offset: -30, unit: "day" };
      else if (kind === "field") node.value = { kind: "field", name: node.field };
      else node.value = DATE_TYPES.includes(datatype) ? new Date().toISOString().slice(0, 10) : defaultScalar(datatype, samples);
      builderChanged(true);
    }, { class: "value-kind" }));
  }

  if (valueKind === "relative_date") {
    const offset = value.offset ?? 0;
    const days = h("input", { type: "number", min: 0, value: Math.abs(offset) });
    const direction = select([{ value: "past", label: "日前" }, { value: "future", label: "日後" }], offset > 0 ? "future" : "past", () => update());
    const update = () => {
      const n = Number(days.value) || 0;
      value.offset = direction.value === "future" ? n : -n;
      builderChanged(false);
    };
    days.addEventListener("input", update);
    row.append(days, direction);
  } else if (valueKind === "field") {
    row.append(select(fieldOptions(origin), value.name, (name) => { value.name = name; builderChanged(false); }, { class: "field-select" }));
  } else if (datatype === "Boolean") {
    row.append(select([{ value: "true", label: "true" }, { value: "false", label: "false" }], String(value), (v) => { node.value = v === "true"; builderChanged(false); }));
  } else {
    const inputType = NUMERIC_TYPES.includes(datatype) ? "number" : DATE_TYPES.includes(datatype) ? "date" : "text";
    const listId = samples.length ? `values-${Math.random().toString(36).slice(2)}` : undefined;
    row.append(h("input", {
      type: inputType, value: value ?? "", list: listId,
      oninput: (e) => { node.value = parseScalar(e.target.value, datatype); builderChanged(false); },
    }));
    if (listId) row.append(h("datalist", { id: listId }, samples.map((s) => h("option", { value: s }))));
  }
}

// ---------------------------------------------------------------- プレビュー

function renderError(container, error) {
  container.replaceChildren();
  if (!error) return;
  const box = h("div", { class: "error-box" });
  if (error.type === "validation") {
    box.append(
      h("div", {}, h("span", { class: "check" }, `${error.doc === "segment-spec" ? "セグメント仕様" : "semantic model"} 検査 ${error.check}`), "　", h("code", {}, error.path)),
      h("div", {}, error.message),
    );
  } else {
    box.append(h("div", { class: "check" }, error.message), error.expression ? h("code", {}, error.expression) : null);
  }
  container.append(box);
}

function renderCount(container, result) {
  container.replaceChildren();
  if (!result?.ok) {
    container.append(h("div", {}, h("span", { class: "number muted" }, "—"), h("span", { class: "unit" }, "人")));
    return;
  }
  container.append(
    h("div", {}, h("span", { class: "number" }, formatNumber(result.count)), h("span", { class: "unit" }, `人 / ${formatNumber(result.total)} 人`)),
    h("div", { class: "bar" }, h("div", { style: `width: ${percent(result.count, result.total)}%` })),
    h("div", { class: "sub" }, `全会員の ${percent(result.count, result.total)}%`),
  );
}

function renderCode(element, result, view, fallbackYaml) {
  element.replaceChildren();
  if (view === "sql") {
    element.append(result?.sql ? result.sql : h("span", { class: "muted" }, "コンパイルに失敗したため SQL はありません"));
  } else {
    const yaml = result?.yaml ?? fallbackYaml;
    element.append(yaml ? yaml : h("span", { class: "muted" }, "まだセグメントがありません"));
  }
}

function renderBuilderPreview() {
  const result = state.builder.last;
  renderCount(document.getElementById("builder-count"), result);
  renderError(document.getElementById("builder-error"), result && !result.ok ? result.error : null);
  renderCode(document.getElementById("builder-code"), result, state.builder.codeView, null);
}

// ---------------------------------------------------------------- チャット

function renderChatLog() {
  const log = document.getElementById("chat-log");
  if (!state.chat.messages.length && !state.chat.busy) return;
  log.replaceChildren();
  for (const message of state.chat.messages) {
    const bubble = h("div", { class: "bubble" }, message.content);
    if (message.meta) bubble.append(message.meta);
    log.append(h("div", { class: `msg ${message.role}` }, bubble));
  }
  if (state.chat.busy) {
    log.append(h("div", { class: "msg assistant thinking" }, h("div", { class: "bubble" }, h("span", { class: "dots" }, "claude -p が YAML を書いて、pickset が検査しています"))));
  }
  log.scrollTop = log.scrollHeight;
}

function attemptsMeta(result) {
  const attempts = result.attempts ?? [];
  const parts = [];
  attempts.forEach((attempt, index) => {
    if (attempt.error) {
      const reason = attempt.error.type === "validation" ? `検査 ${attempt.error.check}（${attempt.error.message}）` : attempt.error.message;
      parts.push(h("div", {}, h("span", { class: "retry" }, `${index + 1} 回目: 失敗`), ` ${reason}`));
    } else {
      parts.push(h("div", {}, h("span", { class: "ok" }, `${index + 1} 回目: 検査とコンパイルを通過`), ` → ${formatNumber(result.count)} 人`));
    }
  });
  if (!result.ok && !attempts.length) parts.push(h("div", {}, h("span", { class: "ng" }, "失敗"), ` ${result.error.message}`));
  return h("div", { class: "meta" }, parts);
}

async function sendChat(text) {
  if (state.chat.busy || !text.trim()) return;
  state.chat.messages.push({ role: "user", content: text.trim() });
  state.chat.busy = true;
  renderChatLog();
  const payload = {
    messages: state.chat.messages.map(({ role, content }) => ({ role, content })),
    current_yaml: state.chat.yaml,
  };
  let result;
  try {
    result = await api("/api/chat", { method: "POST", body: payload });
  } catch (error) {
    result = { ok: false, error: { message: String(error) } };
  }
  state.chat.busy = false;
  state.chat.messages.push({ role: "assistant", content: result.reply || "（説明なし）", meta: attemptsMeta(result) });
  if (result.ok) {
    state.chat.yaml = result.yaml;
    state.chat.last = result;
    document.getElementById("chat-file").value = result.segment.segment.name;
  } else if (result.yaml) {
    state.chat.last = { ok: false, yaml: result.yaml, error: result.error };
  }
  renderChatLog();
  renderChatPreview();
}

function renderChatPreview() {
  const result = state.chat.last;
  renderCount(document.getElementById("chat-count"), result);
  renderError(document.getElementById("chat-error"), result && !result.ok ? result.error : null);
  renderCode(document.getElementById("chat-code"), result, state.chat.codeView, null);
  const ready = Boolean(result?.ok);
  for (const id of ["chat-to-builder", "chat-save", "chat-run"]) document.getElementById(id).disabled = !ready;
}

// ---------------------------------------------------------------- 保存

async function saveSegment(file, segment) {
  if (!file.trim()) {
    toast("保存ファイル名を入れてください");
    return false;
  }
  const result = await api(`/api/segments/${encodeURIComponent(file.trim())}`, { method: "PUT", body: { segment } });
  if (!result.ok) {
    toast(`保存できません: ${result.error.message}`);
    return false;
  }
  toast(`保存しました: ${result.file}.yaml`);
  await refreshSegmentOptions();
  return result.file;
}

async function refreshSegmentOptions() {
  const segments = await api("/api/segments");
  const open = document.getElementById("builder-open");
  open.replaceChildren(h("option", { value: "" }, "保存済みを開く…"), ...segments.map((s) => h("option", { value: s.file }, s.name)));
  return segments;
}

async function openSavedInBuilder(file) {
  const saved = await api(`/api/segments/${encodeURIComponent(file)}`);
  const compiled = await api("/api/compile", { method: "POST", body: { yaml: saved.yaml } });
  if (!compiled.ok) {
    toast("このファイルはコンパイルに失敗するため開けません");
    return;
  }
  loadIntoBuilder(compiled.segment, file);
  switchTab("builder");
}

// ---------------------------------------------------------------- 結果確認

async function renderSegmentList() {
  const segments = await refreshSegmentOptions();
  const list = document.getElementById("segment-list");
  list.replaceChildren();
  if (state.run.unsaved) {
    list.append(h("li", { class: `unsaved ${state.run.selected === null ? "active" : ""}`, onclick: () => { state.run.selected = null; runSelected(); } },
      h("div", { class: "grow" }, state.run.unsaved.segment.segment.name, h("span", { class: "file" }, "未保存"))));
  }
  for (const segment of segments) {
    list.append(h("li", { class: state.run.selected === segment.file ? "active" : "", onclick: () => { state.run.selected = segment.file; runSelected(); } },
      h("div", { class: "grow" }, segment.name, h("span", { class: "file" }, `${segment.file}.yaml`))));
  }
}

async function runSelected() {
  renderSegmentList();
  const main = document.getElementById("run-main");
  main.replaceChildren(h("p", { class: "muted dots" }, "実行しています"));
  let body;
  let file = state.run.selected;
  if (file === null) {
    if (!state.run.unsaved) return;
    body = { segment: state.run.unsaved.segment };
  } else {
    const saved = await api(`/api/segments/${encodeURIComponent(file)}`);
    body = { yaml: saved.yaml };
  }
  const result = await api("/api/run", { method: "POST", body });
  renderRunResult(main, result, file);
}

function renderRunResult(main, result, file) {
  main.replaceChildren();
  if (!result.ok) {
    renderError(main, result.error);
    if (result.sql) main.append(h("pre", { class: "code" }, result.sql));
    return;
  }
  const name = result.segment.segment.name;
  main.append(
    h("div", { class: "run-head" },
      h("div", { class: "grow" }, h("h2", {}, name), h("div", { class: "muted" }, file ? `segments/${file}.yaml` : "未保存")),
      h("button", { onclick: () => { loadIntoBuilder(result.segment, file ?? ""); switchTab("builder"); } }, "ビルダーで開く"),
    ),
    h("div", { class: "kpis" },
      h("div", { class: "kpi" }, h("div", { class: "label" }, "該当する会員"), h("div", { class: "value" }, formatNumber(result.count), h("small", {}, "人"))),
      h("div", { class: "kpi" }, h("div", { class: "label" }, "全会員に占める割合"), h("div", { class: "value" }, percent(result.count, result.total), h("small", {}, "%"))),
      h("div", { class: "kpi" }, h("div", { class: "label" }, "全会員"), h("div", { class: "value" }, formatNumber(result.total), h("small", {}, "人"))),
    ),
  );

  if (result.breakdowns.length) {
    const grid = h("div", { class: "breakdowns" });
    for (const breakdown of result.breakdowns) {
      const box = h("div", { class: "breakdown" }, h("h4", {}, breakdown.field));
      for (const item of breakdown.items) {
        const segmentShare = result.count ? item.count / result.count : 0;
        const totalShare = item.total / result.total;
        const scale = Math.max(...breakdown.items.map((i) => Math.max(result.count ? i.count / result.count : 0, i.total / result.total)));
        box.append(h("div", { class: "bd-row", title: `セグメント内 ${(segmentShare * 100).toFixed(1)}% / 全体 ${(totalShare * 100).toFixed(1)}%` },
          h("span", {}, item.value),
          h("div", { class: "track" },
            h("div", { class: "seg", style: `width: ${(segmentShare / scale) * 100}%` }),
            h("div", { class: "all", style: `left: ${(totalShare / scale) * 100}%` }),
          ),
          h("span", { class: "num" }, `${formatNumber(item.count)} 人`),
        ));
      }
      grid.append(box);
    }
    main.append(h("div", { class: "bd-note" }, "棒はセグメント内の構成比、縦線は全会員の構成比"), grid);
  }

  main.append(
    h("details", { class: "code-details" }, h("summary", {}, "セグメント仕様（YAML）"), h("pre", { class: "code" }, result.yaml)),
    h("details", { class: "code-details" }, h("summary", {}, "生成された SQL"), h("pre", { class: "code" }, result.sql)),
    h("h4", {}, `該当する会員（先頭 ${result.rows.length} 件）`),
    h("div", { class: "table-wrap" }, h("table", { class: "sample" },
      h("thead", {}, h("tr", {}, result.columns.map((c) => h("th", {}, c)))),
      h("tbody", {}, result.rows.map((row) => h("tr", {}, row.map((v) => h("td", {}, v ?? "NULL"))))),
    )),
  );
}

function openInRun(segment) {
  state.run.unsaved = { segment: clone(segment) };
  state.run.selected = null;
  switchTab("run");
  runSelected();
}

// ---------------------------------------------------------------- 起動

function bindCodeTabs(sectionId, key, render) {
  document.querySelectorAll(`#${sectionId} .code-tabs button`).forEach((button) => {
    button.addEventListener("click", () => {
      state[key].codeView = button.dataset.code;
      document.querySelectorAll(`#${sectionId} .code-tabs button`).forEach((b) => b.classList.toggle("active", b === button));
      render();
    });
  });
}

async function main() {
  state.model = await api("/api/model");
  document.getElementById("model-name").textContent = `semantic model: ${state.model.name}`;

  document.querySelectorAll(".tabs button").forEach((b) => b.addEventListener("click", () => switchTab(b.dataset.tab)));

  // ビルダー
  const population = document.getElementById("segment-population");
  for (const d of state.model.datasets.filter((d) => d.population_key)) population.append(h("option", { value: d.id }, d.id));
  population.addEventListener("change", (e) => { state.builder.doc.segment.population = e.target.value; builderChanged(true); });
  document.getElementById("segment-name").addEventListener("input", (e) => { state.builder.doc.segment.name = e.target.value; builderChanged(false); });
  document.getElementById("builder-new").addEventListener("click", () => loadIntoBuilder(newDocument()));
  document.getElementById("builder-open").addEventListener("change", (e) => {
    if (e.target.value) openSavedInBuilder(e.target.value);
    e.target.value = "";
  });
  document.getElementById("builder-save").addEventListener("click", () => saveSegment(document.getElementById("builder-file").value, state.builder.doc));
  document.getElementById("builder-run").addEventListener("click", () => {
    if (!state.builder.last?.ok) return toast("コンパイルが通ってから実行してください");
    openInRun(state.builder.doc);
  });
  bindCodeTabs("tab-builder", "builder", renderBuilderPreview);

  // チャット
  const input = document.getElementById("chat-input");
  document.getElementById("chat-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const text = input.value;
    input.value = "";
    sendChat(text);
  });
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      document.getElementById("chat-form").requestSubmit();
    }
  });
  document.querySelectorAll(".suggestions button").forEach((b) => b.addEventListener("click", () => sendChat(b.textContent)));
  const emptyChat = document.getElementById("chat-log").innerHTML;
  document.getElementById("chat-reset").addEventListener("click", () => {
    if (state.chat.busy) return;
    state.chat = { messages: [], yaml: null, last: null, codeView: state.chat.codeView, busy: false };
    document.getElementById("chat-log").innerHTML = emptyChat;
    document.querySelectorAll(".suggestions button").forEach((b) => b.addEventListener("click", () => sendChat(b.textContent)));
    renderChatPreview();
  });
  document.getElementById("chat-to-builder").addEventListener("click", () => {
    loadIntoBuilder(state.chat.last.segment);
    switchTab("builder");
  });
  document.getElementById("chat-save").addEventListener("click", () => saveSegment(document.getElementById("chat-file").value, state.chat.last.segment));
  document.getElementById("chat-run").addEventListener("click", () => openInRun(state.chat.last.segment));
  bindCodeTabs("tab-chat", "chat", renderChatPreview);
  renderChatPreview();

  // 最初は例のセグメントをビルダーに読み込む
  const segments = await refreshSegmentOptions();
  const first = segments.find((s) => s.file === "関東の延滞経験者") ?? segments[0];
  if (first) {
    const saved = await api(`/api/segments/${encodeURIComponent(first.file)}`);
    const compiled = await api("/api/compile", { method: "POST", body: { yaml: saved.yaml } });
    loadIntoBuilder(compiled.ok ? compiled.segment : newDocument(), first.file);
  } else {
    loadIntoBuilder(newDocument());
  }

  // URL の #chat / #run で、そのタブを開いた状態から始める
  const initialTab = location.hash.slice(1);
  if (initialTab === "chat") switchTab("chat");
  if (initialTab === "run" && segments.length) {
    state.run.selected = segments[0].file;
    switchTab("run");
    runSelected();
  }
}

main();
