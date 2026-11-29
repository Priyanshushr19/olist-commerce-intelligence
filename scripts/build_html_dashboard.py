#!/usr/bin/env python3
"""
Interactive HTML Dashboard Data Builder & QA Case Generator
Project: E-Commerce Product & Customer Intelligence Platform (Olist)

Reads processed Star Schema CSVs from data/processed/, validates PK/FK integrity,
builds compact JSON data for dashboard/src/olist_shell.html + dashboard/src/olist_logic.js,
and exports QA reconciliation cases to data/qa/olist_checks.json.
"""

import json
from pathlib import Path
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROC_DIR = ROOT / "data" / "processed"
QA_DIR = ROOT / "data" / "qa"
DASH_DIR = ROOT / "dashboard"


def ix(values):
    return {v: idx for idx, v in enumerate(values)}


def cents(series):
    return (series * 100).round().astype(int)


def pack_rows(*cols):
    return (
        pd.DataFrame(dict(enumerate(cols)))
        .astype(object)
        .where(lambda x: x.notna(), None)
        .values.tolist()
    )


def main() -> None:
    o, i, c, p, s, d = [
        pd.read_csv(PROC_DIR / f"{name}.csv")
        for name in [
            "fact_orders",
            "fact_order_items",
            "dim_customers",
            "dim_products",
            "dim_sellers",
            "dim_dates",
        ]
    ]

    assert o.order_id.is_unique and not i.duplicated(["order_id", "order_item_id"]).any()
    assert (
        i.order_id.isin(o.order_id).all()
        and i.product_id.isin(p.product_id).all()
        and i.seller_id.isin(s.seller_id).all()
        and o.customer_unique_id.isin(c.customer_unique_id).all()
        and o.order_date_id.isin(d.date_id).all()
    )

    states = sorted(c.customer_state.unique())
    cats = sorted(p.product_category_name_en.unique())
    statuses = sorted(o.order_status.unique())
    dates = d.date_id.tolist()

    cstate = c.set_index("customer_unique_id").customer_state
    actual = o.order_delivered_customer_date.str[:10]
    est = o.order_estimated_delivery_date.str[:10]
    late = (pd.to_datetime(actual) - pd.to_datetime(est)).dt.days

    data = {
        "states": states,
        "cats": cats,
        "statuses": statuses,
        "dates": dates,
        "sellers": [f"{r.seller_city}, {r.seller_state} · {r.seller_id}" for r in s.itertuples()],
        "products": p.product_id.tolist(),
        "min": o.order_date_id.min(),
        "max": o.order_date_id.max(),
    }
    data["o"] = pack_rows(
        o.order_date_id.map(ix(dates)),
        o.customer_unique_id.map(ix(c.customer_unique_id)),
        o.customer_unique_id.map(cstate).map(ix(states)),
        o.order_status.map(ix(statuses)),
        cents(o.total_order_value),
        cents(o.total_payment_value),
        cents(o.total_items_value),
        cents(o.total_freight_value),
        late,
        o.delivery_duration_days,
        o.dispatch_lead_time_days,
        o.review_score,
        o.has_review_comment,
    )
    data["i"] = pack_rows(
        i.order_id.map(ix(o.order_id)),
        i.product_id.map(ix(p.product_id)),
        i.product_id.map(p.set_index("product_id").product_category_name_en).map(ix(cats)),
        i.seller_id.map(ix(s.seller_id)),
        cents(i.item_total_value),
        cents(i.item_price),
        cents(i.item_freight),
    )
    data["payment"] = o.primary_payment_type.fillna("Unknown").tolist()
    data["lifetime"] = cents(c.lifetime_spend).tolist()
    data["first"] = (
        o[o.order_status.eq("delivered")]
        .groupby("customer_unique_id")
        .order_date_id.min()
        .reindex(c.customer_unique_id)
        .fillna("")
        .tolist()
    )

    data_js = "const D=" + json.dumps(data, separators=(",", ":"), allow_nan=False) + ";"

    def expected(mask, line):
        a = o[mask]
        f = a[a.order_status.eq("delivered")]
        l = late.loc[f.index]
        q = i[line & i.order_id.isin(f.order_id)]
        n = f.customer_unique_id.value_counts()
        dispatch = f.dispatch_lead_time_days
        return {
            "orders": len(a),
            "statuses": a.order_status.value_counts().reindex(statuses, fill_value=0).tolist(),
            "delivered": len(f),
            "canceled": int(a.order_status.eq("canceled").sum()),
            "gross": int(cents(f.total_order_value).sum()),
            "paid": int(cents(f.total_payment_value).sum()),
            "merch": int(cents(f.total_items_value).sum()),
            "freight": int(cents(f.total_freight_value).sum()),
            "customers": len(n),
            "repeat": int(n.ge(2).sum()),
            "actual": int(l.notna().sum()),
            "late": int(l.gt(0).sum()),
            "lateDays": float(l[l.gt(0)].sum()),
            "missing": int(l.isna().sum()),
            "deliveryN": int(f.delivery_duration_days.notna().sum()),
            "delivery": float(f.delivery_duration_days.sum()),
            "negative": int(dispatch.lt(0).sum()),
            "dispatchN": int(dispatch.ge(0).sum()),
            "dispatch": float(dispatch[dispatch.ge(0)].sum()),
            "reviewN": int(f.review_score.notna().sum()),
            "review": float(f.review_score.sum()),
            "lines": len(q),
            "itemGross": int(cents(q.item_total_value).sum()),
        }

    all_o = o.order_id.notna()
    all_i = i.order_id.notna()
    base = o.order_date_id.between("2018-01-01", "2018-06-30") & o.customer_unique_id.map(cstate).eq("SP")
    subset = i.product_id.map(p.set_index("product_id").product_category_name_en).eq("bed_bath_table")
    seller = (
        i.loc[subset & i.order_id.isin(o.loc[base & o.order_status.eq("delivered"), "order_id"]), "seller_id"]
        .value_counts()
        .index[0]
    )
    cases = [
        ([data["min"], data["max"], -1, -1, -1], expected(all_o, all_i)),
        (["2018-01-01", "2018-06-30", states.index("SP"), -1, -1], expected(base, all_i)),
        (
            ["2018-01-01", "2018-06-30", states.index("SP"), cats.index("bed_bath_table"), ix(s.seller_id)[seller]],
            expected(base & o.order_id.isin(i.loc[subset & i.seller_id.eq(seller), "order_id"]), subset & i.seller_id.eq(seller)),
        ),
    ]

    first = o.loc[o.order_status.eq("delivered")].groupby("customer_unique_id").order_date_id.min()
    spend = c.set_index("customer_unique_id").lifetime_spend
    for (filters, exp), mask in zip(
        cases,
        [all_o, base, base & o.order_id.isin(i.loc[subset & i.seller_id.eq(seller), "order_id"])],
    ):
        f = o.loc[mask & o.order_status.eq("delivered")]
        people = f.customer_unique_id.unique()
        exp.update(
            newCustomers=int(first.loc[people].between(*filters[:2]).sum()),
            lifetime=int(cents(spend.loc[people]).sum()),
            payment=f.primary_payment_type.fillna("Unknown").value_counts().to_dict(),
        )

    QA_DIR.mkdir(parents=True, exist_ok=True)
    (QA_DIR / "olist_checks.json").write_text(json.dumps(cases), encoding="utf-8")

    shell_path = DASH_DIR / "src" / "olist_shell.html"
    logic_path = DASH_DIR / "src" / "olist_logic.js"
    if shell_path.exists() and logic_path.exists():
        html = shell_path.read_text(encoding="utf-8")
        logic = logic_path.read_text(encoding="utf-8")
        html = html.replace("/*DATA*/", data_js).replace("/*LOGIC*/", logic)
        (DASH_DIR / "Olist_Commerce_Intelligence_Dashboard.html").write_text(html, encoding="utf-8")
        print(f"Rebuilt {DASH_DIR / 'Olist_Commerce_Intelligence_Dashboard.html'}")

    print(f"Saved QA checks to {QA_DIR / 'olist_checks.json'}")


if __name__ == "__main__":
    main()
