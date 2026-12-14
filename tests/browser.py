"""Exercise the shipped module in Edge against a simulated Home Assistant transport."""

import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
COMP = ROOT / "custom_components" / "handla"
sys.path.insert(0, str(COMP))
from groceries import classify, load_catalog

load_catalog()

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge")
    for lang in ("sv", "en"):
        page = browser.new_page(viewport={"width": 390, "height": 920}, has_touch=True)
        page.set_default_timeout(6000)
        page.route(
            "https://handla.test/handla/names.json*",
            lambda route: route.fulfill(
                path=COMP / "names.json", headers={"Access-Control-Allow-Origin": "*"}
            ),
        )
        page.route(
            "https://handla.test/handla/foods.json*",
            lambda route: route.fulfill(
                path=COMP / "foods.json", headers={"Access-Control-Allow-Origin": "*"}
            ),
        )
        page.set_content("""<style>body{background:#edf1ef;font:16px 'Segoe UI';margin:12px}
        body.dark{background:#111715;--card-background-color:#202925;--primary-text-color:#edf6f1}</style>
        <base href="https://handla.test/"><handla-card></handla-card>""")
        page.add_script_tag(path=str(COMP / "handla-card.js"))
        sv = lang == "sv"
        names = (
            [
                "3 Bananer",
                "Tomater 500 g",
                "Surdegsbröd",
                "Mjölk 2 L",
                "12 Ägg",
                "Frysta ärtor 1 kg",
                "Kaffe",
            ]
            if sv
            else [
                "3 Bananas",
                "Tomatoes 500 g",
                "Sourdough",
                "Milk 2 L",
                "12 Eggs",
                "Frozen peas 1 kg",
                "Coffee",
            ]
        )
        rows = [
            {
                "uid": str(idx),
                "summary": n,
                "description": "[handla:auto:" + classify(n) + "]",
                "status": "needs_action" if idx != 6 else "completed",
            }
            for idx, n in enumerate(names)
        ]
        page.evaluate(
            """([lang,rows])=>{
          if(lang==='en') document.body.className='dark';
          window.card=document.querySelector('handla-card');
          const state={state:"6",attributes:{friendly_name:lang==='sv'?'Veckohandel':'Weekly shop',handla_revision:1}};
          window.h={language:lang,states:{'todo.test':state},callWS:async()=>({items:structuredClone(rows)}),
          callService:async(domain,action,data,target)=>{
            if(domain==='handla' && action==='manage_category' && target.entity_id==='todo.test'){
              const categories=state.attributes.handla_categories??={};
              if(data.operation==='remove'){
                delete categories[data.category_id];
                for(const row of rows) if(row.description?.includes(data.category_id))row.description='[handla:auto:produce]';
              }
              else categories[data.category_id||'c123']={title:data.title,icon:data.icon};
              state.attributes.handla_revision++;card.hass=h;
              return;
            }
            if(window.fail||domain!=='todo'||target.entity_id!=='todo.test') throw Error();
            if(action==='add_item') rows.push({uid:'added',summary:data.item,status:'needs_action'});
            if(action==='remove_item') rows=rows.filter(i=>i.uid!==data.item);
            if(action==='update_item'){
              const i=rows.find(i=>i.uid===data.item);
              if(data.status)i.status=data.status;
              if(data.rename)Object.assign(i,{summary:data.rename,description:data.description});
            }
          }};
          card.setConfig({entity:'todo.test'});card.hass=h;
        }""",
            [lang, rows],
        )
        expect(page.locator("#produce .row")).to_have_count(2)
        expect(page.locator("#dairy b").first).to_have_text("2 L")
        if len(sys.argv) > 1:
            page.locator("ha-card").screenshot(
                path=str(Path(sys.argv[1]) / f"{lang}.png")
            )
        inp = page.locator("#add input")
        expect(page.locator("#manage")).to_have_text(
            "Kategorier" if sv else "Categories"
        )
        inp.fill("2 kvist" if sv else "2 plum tom")
        first = page.locator("#suggestions [role=option]").first
        expect(first).to_be_visible()
        if sv:
            inp.press("ArrowDown")
            inp.press("Enter")
        else:
            first.tap()
        expect(inp).to_have_value("2 Kvisttomater" if sv else "2 Plum tomatoes")
        inp.fill("")
        page.locator("#manage").tap()
        page.locator("#categoryName").fill("Garden")
        page.locator("#icons button").nth(1).tap()
        page.locator("#categoryForm .primary").click()
        expect(page.locator("#categories")).not_to_be_visible()
        page.locator("#manage").click()
        page.locator("#categoryList").select_option("c123")
        expect(page.locator("#icon")).to_have_value("🌱")
        if len(sys.argv) > 1:
            page.locator("#categories").screenshot(
                path=str(Path(sys.argv[1]) / f"categories-{lang}.png")
            )
        page.locator("#categoryName").fill("Herbs")
        page.locator("#categoryForm .primary").click()
        page.locator("#produce .more").first.click()
        expect(page.locator("#edit option[value=c123]")).to_have_text("🌱 Herbs")
        page.locator("#edit select").select_option("c123")
        page.locator("#edit .primary").click()
        expect(page.locator("#c123 .row")).to_have_count(1)
        page.on("dialog", lambda d: d.accept())
        page.locator("#manage").click()
        page.locator("#categoryList").select_option("c123")
        page.locator("#drop").click()
        expect(page.locator("#c123")).to_have_count(0)
        page.evaluate("h.language=h.language==='sv'?'en':'sv';card.hass=h")
        expect(page.locator("#manage")).to_have_text(
            "Categories" if sv else "Kategorier"
        )
        page.evaluate("h.language=h.language==='sv'?'en':'sv';card.hass=h")
        inp.fill("<b>test</b>")
        page.evaluate(
            "h.states['todo.test'].attributes.handla_revision++; card.hass=h;window.fail=true"
        )
        inp.press("Enter")
        expect(page.locator("#status")).not_to_be_empty()
        expect(inp).to_have_value("<b>test</b>")
        page.evaluate("window.fail=false")
        inp.press("Enter")
        expect(page.locator("#other span")).to_have_text("<b>test</b>")
        page.locator("#other .more").tap()
        page.locator("#edit select").select_option("pets")
        page.locator("#edit input").fill("Pet food")
        page.locator("#edit .primary").click()
        page.locator("#pets .check").tap()
        page.locator("#done summary").click()
        page.locator("#done .check").last.click()
        page.locator("#pets .more").click()
        page.locator("#remove").click()
        expect(page.locator("#pets")).to_have_count(0)
        page.set_viewport_size({"width": 320, "height": 720})
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        page.close()
        print(lang, "passed")
    browser.close()
