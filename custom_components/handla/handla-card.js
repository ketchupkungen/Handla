/** Handla dashboard module. All grocery text is inserted as plain text. */
const groups = {
  produce: ["🥬", "Fruit & vegetables", "Frukt & grönt"],
  bakery: ["🥖", "Bakery", "Bröd & bageri"],
  protein: ["🐟", "Meat, fish & plant proteins", "Kött, fisk & vego"],
  dairy: ["🥛", "Dairy & eggs", "Mejeri & ägg"],
  pantry: ["🥫", "Pantry", "Skafferi"],
  drinks: ["🧃", "Drinks", "Dryck"],
  snacks: ["🍫", "Snacks & sweets", "Snacks & godis"],
  frozen: ["🧊", "Frozen", "Frysvaror"],
  home: ["🧼", "Household & care", "Hem & hygien"],
  pets: ["🐾", "Pets", "Husdjur"],
  other: ["🛍️", "Other", "Övrigt"],
};
const tag = /^\[handla:(auto|fixed):([a-z]+)\]\n?/;
const amount = String.raw`\d+(?:[.,]\d+)?(?:\s*(?:kg|g|hg|mg|ml|cl|dl|l|liter|litres?|liters?|st|stycken|pcs|pieces?|pack|paket|pkt|förp|burkar|påsar|bottles?|bags?|cans?|oz|lbs?|x))?`;
const leading = new RegExp("^(" + amount + ")\\s+(.+)$", "iu");
const trailing = new RegExp("^(.+?)\\s+(" + amount + ")$", "iu");

/** Split familiar amounts for display while preserving the original native summary. */
function splitTitle(title) {
  const first = title.match(leading);
  if (first) return [first[2], first[1]];
  const last = title.match(trailing);
  return last ? last.slice(1) : [title, ""];
}

/** Render a single shared list using only native Home Assistant actions. */
class HandlaCard extends HTMLElement {
  /** Provide a dashboard suggestion for the first available Handla list. */
  static getStubConfig(hass) {
    return {
      entity:
        Object.keys(hass.states).find(
          (k) => hass.states[k].attributes.handla_revision,
        ) || "todo.handla",
    };
  }

  /** Create persistent input controls to protect drafts during background updates. */
  constructor() {
    super();
    this.attachShadow({ mode: "open" }).innerHTML = `
    <style>
:host{--accent:#17694e;--soft:color-mix(in srgb,#42b68c 12%,var(--card-background-color,#fff));color:var(--primary-text-color,#202c28)}
*{box-sizing:border-box}
ha-card{display:block;padding:18px;background:var(--ha-card-background,var(--card-background-color,#fff));border-radius:var(--ha-card-border-radius,20px);color:inherit;font:inherit;overflow-wrap:anywhere}
header,footer,.row,#add,.check{display:flex;align-items:center}
header{justify-content:space-between;font-size:13px}
.brand{font-size:12px;letter-spacing:2px;font-weight:800}
h2{font-size:25px;line-height:1.25;margin:10px 0}
progress{display:block;width:100%;height:6px;appearance:none;border:0;border-radius:6px;overflow:hidden;background:var(--soft);accent-color:#349974}
progress::-webkit-progress-bar{background:var(--soft)}
progress::-webkit-progress-value{background:#349974}
button,input,select{font:inherit;color:inherit;background:none;border:0;border-radius:11px;min-height:44px;min-width:0}
button,summary{cursor:pointer}
button:disabled{opacity:.55}
:focus-visible{outline:3px solid var(--primary-color,#2483cc);outline-offset:1px}
button:hover,summary:hover{background:var(--soft)}
#add{background:var(--soft);padding:4px;margin:18px 0 12px;border-radius:15px}
input,select{font-size:16px;width:100%;padding:0 10px}
input::placeholder{color:inherit;opacity:.72}
button.primary{background:var(--accent);color:white;min-width:44px;font-weight:600}
#add button{font-size:24px}
summary{font-size:15px;font-weight:650;line-height:22px;padding:11px 3px;border-radius:9px}
summary::marker{font-size:11px}
details{margin-top:5px}
.row{border-bottom:1px solid var(--divider-color,#8883)}
.check{flex:1;text-align:left;gap:12px;padding:8px 4px;min-height:50px}
.check span{flex:1;overflow-wrap:anywhere}
i{border:2px solid currentColor;width:22px;height:22px;flex-shrink:0;border-radius:50%;opacity:.65;font:16px/18px sans-serif;text-align:center}
b{font-size:14px;font-weight:550;max-width:40%}
#done i{background:var(--accent);color:white;opacity:1;border-color:var(--accent)}
#done .check span{text-decoration:line-through;opacity:.7}
.more{width:44px;letter-spacing:1px}
#status:not(:empty),[role=alert]:not(:empty){padding:12px 0}
dialog{background:var(--card-background-color,#fff);color:inherit;width:min(380px,94%);border:none;border-radius:18px;padding:20px}
dialog::backdrop{background:#091e1a88}
h3{margin:0 0 14px}
label{display:block;font-size:14px;margin:12px 0}
dialog input,select{background:var(--soft);margin-top:5px}
option{background:var(--card-background-color,#fff)}
footer{gap:4px;flex-wrap:wrap;justify-content:flex-end;margin-top:18px}
footer button{padding:0 10px}
#remove{margin-right:auto;color:var(--error-color,#b3261e)}
</style>
    <ha-card>
      <header><span class="brand">HANDLA</span><span id="counts"></span></header>
      <h2></h2><progress value="0" max="1"></progress>
      <form id="add"><input required maxlength="250" autocomplete="off" enterkeyhint="done"><button class="primary">＋</button></form>
      <div role="status" id="status"></div>
      <main></main>
      <dialog aria-labelledby="heading"><form id="edit">
        <h3 id="heading"></h3>
        <label><span></span><input required maxlength="500"></label>
        <label><span></span><select></select></label>
        <div role="alert"></div>
        <footer><button type="button" id="remove"></button><button type="button" id="cancel"></button><button class="primary"></button></footer>
      </form></dialog>
    </ha-card>`;
    this.$ = (s) => this.shadowRoot.querySelector(s);
    this.$("#add").onsubmit = (e) => {
      e.preventDefault();
      const input = this.$("#add input"),
        value = input.value;
      if (value.trim())
        this.write("add_item", { item: value.trim() }, () => {
          if (input.value === value) input.value = "";
          input.focus();
        });
    };
    this.$("#cancel").onclick = () => this.$("dialog").close();
    this.$("#remove").onclick = () => {
      if (confirm(this.t("Remove this item?", "Ta bort varan?")))
        this.write("remove_item", { item: this.editing.uid }, () =>
          this.$("dialog").close(),
        );
    };
    this.$("#edit").onsubmit = (e) => {
      e.preventDefault();
      const i = this.editing,
        name = this.$("#edit input").value.trim();
      if (!name) return;
      const group = this.$("select").value;
      const notes = (i.description || "").replace(tag, "");
      const description =
        (group ? "[handla:fixed:" + group + "]" : "[handla:auto:other]") +
        (notes ? "\n" + notes : "");
      this.write(
        "update_item",
        { item: i.uid, rename: name, description },
        () => this.$("dialog").close(),
      );
    };
  }

  /** Bind the card to one native entity and optionally force a language. */
  setConfig(config) {
    if (!/^todo\.\w+$/.test(config.entity))
      throw Error("Handla • entity: todo.inkopslista");
    this.config = config;
    this.$("dialog").close();
    this.key = null;
    this.items = [];
    if (this.h) this.hass = this.h;
  }

  /** Pick the translated phrase for this viewer. */
  t(en, sv) {
    return this.sv ? sv : en;
  }

  /** Refresh only on list changes, connection changes or user locale changes. */
  set hass(h) {
    this.h = h;
    if (!this.config) return;
    const state = h.states[this.config.entity];
    this.sv = (this.config.language || h.language || "en").startsWith("sv");
    const revision = state?.attributes.handla_revision;
    this.ready =
      !!revision && state.state !== "unavailable" && h.connected !== false;
    const key = [
      this.ready,
      revision,
      this.sv,
      state?.attributes.friendly_name,
    ].join("/");
    if (this.key === key) return;
    this.key = key;
    this.$("h2").textContent =
      this.config.title || state?.attributes.friendly_name || "Handla";
    const hint = this.t(
      "Add groceries, e.g. Milk 2 L",
      "Lägg till vara, t.ex. Mjölk 2 L",
    );
    this.$("#add input").placeholder = hint;
    this.$("#add input").setAttribute("aria-label", hint);
    this.$("#add button").setAttribute(
      "aria-label",
      this.t("Add", "Lägg till"),
    );
    this.$("progress").setAttribute("aria-label", this.t("Purchased", "Köpt"));
    if (this.ready) this.load();
    else {
      this.request = (this.request || 0) + 1;
      this.$("dialog").close();
      this.items = [];
      this.draw();
      this.$("#status").textContent = this.t(
        "Handla list unavailable. Check your connection and entity.",
        "Listan är inte tillgänglig. Kontrollera anslutning och entitet.",
      );
    }
  }

  /** Ignore late responses if a newer revision has already arrived. */
  async load() {
    const seq = (this.request = (this.request || 0) + 1);
    if (!this.loaded)
      this.$("#status").textContent = this.t("Loading…", "Hämtar…");
    try {
      const data = await this.h.callWS({
        type: "todo/item/list",
        entity_id: this.config.entity,
      });
      if (seq !== this.request) return;
      this.items = data.items;
      this.loaded = true;
      this.$("#status").textContent = "";
      this.draw();
    } catch {
      if (seq !== this.request) return;
      this.loaded = false;
      this.items = [];
      this.draw();
      const retry = document.createElement("button");
      retry.textContent = this.t(
        "Could not load. Retry",
        "Kunde inte hämta. Försök igen",
      );
      retry.onclick = () => this.load();
      this.$("#status").replaceChildren(retry);
    }
  }

  /** Disable conflicting actions and preserve drafts if Home Assistant rejects a write. */
  async write(action, data, success) {
    if (this.busy || !this.ready) return;
    const editing = this.$("dialog").open;
    const error = this.$(editing ? "[role=alert]" : "#status");
    error.textContent = "";
    if (
      editing &&
      !this.items.some(
        (i) =>
          i.uid === this.editing.uid &&
          i.summary === this.editing.summary &&
          i.description === this.editing.description,
      )
    ) {
      error.textContent = this.t(
        "Item changed. Reopen to edit.",
        "Varan ändrades. Öppna den igen.",
      );
      return;
    }
    this.busy = true;
    this.lock();
    try {
      await this.h.callService("todo", action, data, {
        entity_id: this.config.entity,
      });
      success?.();
      await this.load();
    } catch {
      error.textContent = this.t(
        "Could not save. Check access and try again.",
        "Kunde inte spara. Kontrollera behörigheten och försök igen.",
      );
    } finally {
      this.busy = false;
      this.lock();
    }
  }

  /** Prevent duplicate writes while keeping the add field focused. */
  lock() {
    for (const b of this.shadowRoot.querySelectorAll(
      "button:not(#cancel),select",
    ))
      b.disabled = !!this.busy || !this.ready;
    this.$("#add input").readOnly = !!this.busy || !this.ready;
  }

  /** Open the native modal with the current quantity, title and override. */
  edit(i) {
    this.editing = i;
    this.$("#heading").textContent = this.t("Edit item", "Ändra vara");
    this.$("#edit input").value = i.summary;
    this.$("label span").textContent = this.t(
      "Product and quantity",
      "Vara och mängd",
    );
    this.$("label + label span").textContent = this.t("Category", "Kategori");
    const select = this.$("select");
    select.replaceChildren(new Option(this.t("Automatic", "Automatisk"), ""));
    for (const [key, g] of Object.entries(groups))
      select.add(new Option(g[0] + " " + g[this.sv ? 2 : 1], key));
    const m = i.description?.match(tag);
    select.value = m?.[1] === "fixed" ? m[2] : "";
    this.$("#remove").textContent = this.t("Remove", "Ta bort");
    this.$("#cancel").textContent = this.t("Cancel", "Avbryt");
    this.$("#edit button.primary").textContent = this.t("Save", "Spara");
    this.$("[role=alert]").textContent = "";
    this.$("dialog").showModal();
  }

  /** Render grouped rows and preserve expanded sections and keyboard focus. */
  draw() {
    const main = this.$("main");
    const active = this.shadowRoot.activeElement?.dataset?.focus;
    const closed = new Map([...main.children].map((d) => [d.id, !d.open]));
    main.replaceChildren();
    const done = this.items.filter((i) => i.status === "completed").length;
    this.$("#counts").textContent =
      done + " / " + this.items.length + this.t(" bought", " köpta");
    this.$("progress").max = this.items.length || 1;
    this.$("progress").value = done;
    if (this.ready && this.loaded && done === this.items.length)
      this.$("#status").textContent = done
        ? this.t("All done!", "Allt är köpt!")
        : this.t("Your list is empty.", "Listan är tom.");
    for (const [id, g] of Object.entries({
      ...groups,
      done: ["✓", "Purchased", "Köpta"],
    })) {
      const rows = this.items.filter((i) => {
        const key = i.description?.match(tag)?.[2];
        return (
          (i.status === "completed"
            ? "done"
            : Object.hasOwn(groups, key)
              ? key
              : "other") === id
        );
      });
      if (!rows.length) continue;
      const d = document.createElement("details");
      d.id = id;
      d.open = closed.has(id) ? !closed.get(id) : id !== "done";
      const head = document.createElement("summary");
      head.dataset.focus = id;
      head.textContent = g[0] + "  " + g[this.sv ? 2 : 1] + " · " + rows.length;
      d.append(head);
      for (const i of rows) {
        const row = document.createElement("div");
        row.className = "row";
        row.innerHTML =
          '<button class="check"><i></i><span></span><b></b></button><button class="more">•••</button>';
        const [name, qty] = splitTitle(i.summary);
        const [check, more] = row.querySelectorAll("button");
        check.dataset.focus = i.uid;
        more.dataset.focus = "edit" + i.uid;
        check.setAttribute("role", "checkbox");
        check.setAttribute("aria-checked", String(id === "done"));
        row.querySelector("i").textContent = id === "done" ? "✓" : "";
        row.querySelector("span").textContent = name;
        row.querySelector("b").textContent = qty;
        check.onclick = () =>
          this.write("update_item", {
            item: i.uid,
            status: id === "done" ? "needs_action" : "completed",
          });
        more.setAttribute("aria-label", this.t("Edit ", "Ändra ") + i.summary);
        more.onclick = () => this.edit(i);
        d.append(row);
      }
      main.append(d);
    }
    this.lock();
    if (active && !this.busy)
      [...main.querySelectorAll("[data-focus]")]
        .find((b) => b.dataset.focus === active)
        ?.focus({ preventScroll: true });
  }
}
if (!customElements.get("handla-card")) {
  customElements.define("handla-card", HandlaCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "handla-card",
    name: "Handla",
    description: "Inköpslista · Grocery list",
  });
}
