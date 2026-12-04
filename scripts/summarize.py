#!/usr/bin/env python3
"""
Genera <snapshot>/RESUMEN.md con las cifras clave de un snapshot creado por collect.py:
inventario, costos por mes/servicio, top recursos, hallazgos rápidos y ahorro según Advisor.

Uso:
    python3 scripts/summarize.py data/snapshots/2026-12-04
"""
from __future__ import annotations

import collections
import json
import pathlib
import sys


def load(path: pathlib.Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def money(v: float) -> str:
    return f"{v:,.2f}"


def cost_of(row: dict) -> float:
    for k in ("totalCostUSD", "totalCost", "Cost", "PreTaxCost"):
        if row.get(k) is not None:
            return float(row[k])
    return 0.0


def table(headers: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def main(snap: pathlib.Path) -> str:
    rg = snap / "resource-graph"
    manifest = load(snap / "manifest.json", {})
    subs = load(snap / "meta" / "suscripciones.json", [])
    inv = load(rg / "inventario-recursos.json", [])
    md = [f"# Resumen del snapshot `{snap.name}`", ""]
    md.append(f"Generado: {manifest.get('generated_utc', 'n/d')} · Suscripciones: {len(subs)} · "
              f"Recursos: {len(inv)} · Errores de recolección: {manifest.get('errors', 'n/d')}")
    md.append("")
    md.append("> Cifras de costo en USD cuando la API entrega `CostUSD`; de lo contrario en la moneda de facturación.")
    md.append("")

    # Inventario
    md += ["## Suscripciones", ""]
    quota = {r.get("subscriptionId"): r.get("quotaId") for r in load(rg / "suscripciones-y-grupos.json", [])}
    by_sub = collections.Counter(r.get("subscriptionId") for r in inv)
    md.append(table(["Suscripción", "ID", "Estado", "Oferta (quotaId)", "Recursos"],
                    [[s.get("displayName"), s["subscriptionId"], s.get("state"), quota.get(s["subscriptionId"], ""),
                      by_sub.get(s["subscriptionId"], 0)] for s in subs]))
    md += ["", "## Recursos por tipo (top 25)", ""]
    by_type = collections.Counter((r.get("type") or "").lower() for r in inv)
    md.append(table(["Tipo", "Cantidad"], [[t, n] for t, n in by_type.most_common(25)]))
    by_loc = collections.Counter(r.get("location") for r in inv)
    md += ["", "Regiones: " + ", ".join(f"`{l}` ({n})" for l, n in by_loc.most_common()), ""]

    # Costos
    cost_dir = snap / "costos"
    monthly: dict[str, float] = collections.defaultdict(float)
    by_service: dict[str, float] = collections.defaultdict(float)
    last_month = None
    for f in sorted(cost_dir.glob("*/mensual-servicio-rg/*.json")):
        d = load(f, {})
        month = f.stem
        for row in d.get("rows", []):
            c = cost_of(row)
            monthly[month] += c
    if monthly:
        months_sorted = sorted(monthly)
        # último mes completo = penúltimo si el último es el mes en curso parcial
        last_month = months_sorted[-2] if len(months_sorted) > 1 else months_sorted[-1]
        for f in cost_dir.glob(f"*/mensual-servicio-rg/{last_month}.json"):
            for row in load(f, {}).get("rows", []):
                by_service[row.get("ServiceName") or "(sin servicio)"] += cost_of(row)
        md += ["## Costo mensual (todas las suscripciones)", ""]
        md.append(table(["Mes", "Costo"], [[m, money(monthly[m])] for m in months_sorted]))
        md += ["", f"_El último mes de la tabla puede ser parcial (mes en curso)._", "",
               f"## Costo por servicio — {last_month}", ""]
        total = sum(by_service.values()) or 1
        md.append(table(["Servicio", "Costo", "%"],
                        [[s, money(c), f"{100 * c / total:.1f}%"]
                         for s, c in sorted(by_service.items(), key=lambda x: -x[1])[:20]]))
        md.append("")

        top = []
        for f in cost_dir.glob(f"*/top-recursos/{last_month}.json"):
            top += load(f, {}).get("rows", [])
        top.sort(key=lambda r: -cost_of(r))
        if top:
            md += [f"## Top 25 recursos por costo — {last_month}", ""]
            md.append(table(["Recurso", "Tipo", "Costo"],
                            [[(r.get("ResourceId") or "").split("/")[-1] or "(sin recurso)", r.get("ResourceType"),
                              money(cost_of(r))] for r in top[:25]]))
            md.append("")

        pm: dict[str, float] = collections.defaultdict(float)
        for f in cost_dir.glob(f"*/modelo-precio-amortizado/{last_month}.json"):
            for row in load(f, {}).get("rows", []):
                pm[f"{row.get('PricingModel')} / {row.get('ChargeType')}"] += cost_of(row)
        if pm:
            md += [f"## Modelo de precio (costo amortizado) — {last_month}", "",
                   "Muestra la cobertura de reservas / savings plans / spot frente a OnDemand.", ""]
            md.append(table(["PricingModel / ChargeType", "Costo"],
                            [[k, money(v)] for k, v in sorted(pm.items(), key=lambda x: -x[1])]))
            md.append("")
    else:
        md += ["## Costos", "", "Sin datos de costos en el snapshot (¿falta rol Cost Management Reader?).", ""]

    # Hallazgos rápidos
    md += ["## Hallazgos rápidos (desperdicio evidente)", ""]
    quick = [
        ("discos-huerfanos", "Discos no conectados"),
        ("snapshots-antiguos", "Snapshots > 90 días"),
        ("ips-publicas-sin-asociar", "IPs públicas sin asociar"),
        ("nics-huerfanas", "NICs huérfanas"),
        ("grupos-recursos-vacios", "Resource groups vacíos"),
        ("skus-retirados-o-legacy", "SKUs retirados (Basic IP/LB, discos no administrados)"),
        ("recursos-sin-tags", "Recursos sin etiquetas"),
    ]
    rows = [[label, len(load(rg / f"{name}.json", []))] for name, label in quick]
    vms = load(rg / "maquinas-virtuales.json", [])
    rows.append(["VMs detenidas sin desasignar (siguen cobrando)",
                 sum(1 for v in vms if v.get("powerState") == "PowerState/stopped")])
    rows.append(["VMs Windows sin Azure Hybrid Benefit",
                 sum(1 for v in vms if v.get("osType") == "Windows" and not v.get("licenseType"))])
    plans = load(rg / "app-service-plans.json", [])
    rows.append(["App Service Plans sin apps", sum(1 for p in plans if (p.get("numberOfSites") or 0) == 0)])
    md.append(table(["Hallazgo", "Cantidad"], rows))
    md.append("")

    # Advisor
    adv = load(rg / "advisor-recomendaciones.json", [])
    if adv:
        cats = collections.Counter(a.get("category") for a in adv)
        md += ["## Azure Advisor", "", "Recomendaciones por categoría: " +
               ", ".join(f"{c} ({n})" for c, n in cats.most_common()), ""]
        cost_recs = [a for a in adv if a.get("category") == "Cost"]
        grouped: dict[str, list] = collections.defaultdict(list)
        for a in cost_recs:
            grouped[a.get("problem") or a.get("solution") or "?"].append(a)
        rows = []
        for prob, items in sorted(grouped.items(), key=lambda x: -sum(i.get("annualSavingsAmount") or 0 for i in x[1])):
            annual = sum(i.get("annualSavingsAmount") or 0 for i in items)
            cur = next((i.get("savingsCurrency") for i in items if i.get("savingsCurrency")), "")
            rows.append([prob, len(items), f"{money(annual)} {cur}".strip()])
        if rows:
            md += ["### Ahorro estimado por Advisor (Cost)", "",
                   "_Advisor no deduplica: recomendaciones de reserva y savings plan sobre la misma carga son excluyentes._", ""]
            md.append(table(["Recomendación", "Recursos", "Ahorro anual estimado"], rows))
            md.append("")

    # Seguridad
    scores = load(rg / "defender-secure-score.json", [])
    if scores:
        md += ["## Defender for Cloud — Secure Score", ""]
        names = {s["subscriptionId"]: s.get("displayName") for s in subs}
        md.append(table(["Suscripción", "Score %"],
                        [[names.get(s["subscriptionId"], s["subscriptionId"]),
                          f"{100 * (s.get('percentage') or 0):.0f}%"] for s in scores]))
        md.append("")

    errors = (snap / "errores.log")
    if errors.exists() and errors.stat().st_size:
        md += ["## Errores de recolección", "", "Ver `errores.log`. Primeras líneas:", "", "```"]
        md += errors.read_text(encoding="utf-8").splitlines()[:15]
        md += ["```", ""]
    return "\n".join(md)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    snap_dir = pathlib.Path(sys.argv[1])
    text = main(snap_dir)
    (snap_dir / "RESUMEN.md").write_text(text, encoding="utf-8")
    print(f"Escrito {snap_dir / 'RESUMEN.md'}")
