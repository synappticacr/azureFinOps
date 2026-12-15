#!/usr/bin/env python3
"""
Recolector de SOLO LECTURA de la infraestructura Azure de Synapptica.

Qué hace (todo vía GET/POST de consulta, nunca modifica recursos):
  1. Lista suscripciones accesibles.
  2. Ejecuta todas las consultas KQL de queries/resource-graph/*.kql en Azure Resource Graph
     (inventario, recursos huérfanos, Advisor, Defender, políticas, etc.).
  3. Consulta Cost Management (costo real y amortizado) por suscripción.
  4. Lista presupuestos, reservas y savings plans (si el rol lo permite).
  5. Descarga métricas de utilización (CPU/memoria) de los últimos N días para
     VMs, App Service Plans, bases de datos, AKS y Redis.

Requisitos: Python 3.8+ (solo librería estándar) y Azure CLI autenticado (`az login`).
En Azure Cloud Shell ya está todo instalado.

Uso típico (desde la raíz del repo):
    python3 scripts/collect.py
    python3 scripts/collect.py --months 12 --metrics-days 30
    python3 scripts/collect.py --subscriptions <subId1>,<subId2> --skip-metrics
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request

VERSION = "1.0.0"
ARM = "https://management.azure.com"
REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
KQL_DIR = REPO_ROOT / "queries" / "resource-graph"

# Métricas de plataforma por tipo de recurso (nombres oficiales de Azure Monitor).
METRICS = {
    "microsoft.compute/virtualmachines": ["Percentage CPU", "Available Memory Bytes"],
    "microsoft.web/serverfarms": ["CpuPercentage", "MemoryPercentage"],
    "microsoft.sql/servers/databases": ["cpu_percent"],
    "microsoft.sql/servers/elasticpools": ["cpu_percent"],
    "microsoft.dbforpostgresql/flexibleservers": ["cpu_percent", "memory_percent"],
    "microsoft.dbformysql/flexibleservers": ["cpu_percent", "memory_percent"],
    "microsoft.containerservice/managedclusters": [
        "node_cpu_usage_percentage",
        "node_memory_working_set_percentage",
    ],
    "microsoft.cache/redis": ["percentProcessorTime", "usedmemorypercentage"],
}

RETRY_HEADERS = (
    "Retry-After",
    "x-ms-ratelimit-microsoft.costmanagement-entity-retry-after",
    "x-ms-ratelimit-microsoft.costmanagement-tenant-retry-after",
    "x-ms-ratelimit-microsoft.costmanagement-qpu-retry-after",
    "x-ms-ratelimit-microsoft.costmanagement-clienttype-retry-after",
)


class AzureError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(f"HTTP {status}: {detail}")
        self.status = status
        self.detail = detail


class Logger:
    def __init__(self, path: pathlib.Path):
        self.path = path
        self.errors = 0

    def info(self, msg: str) -> None:
        print(msg, flush=True)

    def error(self, ctx: str, err: Exception) -> None:
        self.errors += 1
        line = f"[{utcnow():%Y-%m-%dT%H:%M:%SZ}] {ctx}: {err}"
        print(f"  ! {ctx}: {str(err)[:200]}", file=sys.stderr, flush=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")


class Azure:
    """Cliente REST mínimo para ARM usando el token de Azure CLI."""

    def __init__(self, log: Logger, auth: str = "cli"):
        self.log = log
        self.auth = auth
        self._token: str | None = None
        self._exp = 0.0
        self.tenant_id: str | None = None

    def token(self) -> str:
        if self.auth == "proxy":
            # El proxy de red del entorno reemplaza este valor por la credencial guardada.
            return "proxy-injected"
        if self._token and time.time() < self._exp - 300:
            return self._token
        out = subprocess.run(
            ["az", "account", "get-access-token", "--resource", ARM, "-o", "json"],
            capture_output=True,
            text=True,
        )
        if out.returncode != 0:
            raise SystemExit(
                "No se pudo obtener token de Azure CLI. Ejecute `az login` primero.\n" + out.stderr
            )
        data = json.loads(out.stdout)
        self._token = data["accessToken"]
        exp = data.get("expires_on")
        self._exp = float(exp) if exp else time.time() + 1800
        self.tenant_id = data.get("tenant")
        return self._token

    @staticmethod
    def _retry_after(headers) -> int | None:
        waits = []
        for h in RETRY_HEADERS:
            v = headers.get(h) if headers else None
            if v:
                try:
                    waits.append(int(float(v)))
                except ValueError:
                    pass
        return max(waits) if waits else None

    def request(self, method: str, url: str, body: dict | None = None, retries: int = 6) -> dict:
        if url.startswith("/"):
            url = ARM + url
        data = json.dumps(body).encode() if body is not None else None
        for attempt in range(retries):
            req = urllib.request.Request(
                url,
                data=data,
                method=method,
                headers={
                    "Authorization": f"Bearer {self.token()}",
                    "Content-Type": "application/json",
                    "User-Agent": f"azure-infra-assessment/{VERSION}",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=180) as resp:
                    raw = resp.read()
                    return json.loads(raw) if raw else {}
            except urllib.error.HTTPError as e:
                if e.code == 401 and self.auth == "proxy":
                    raise SystemExit("HTTP 401: el token inyectado por el proxy expiró o es inválido. Renueve la credencial.")
                if e.code == 401 and attempt == 0:
                    self._token = None
                    continue
                if e.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                    wait = self._retry_after(e.headers) or min(60, 5 * 2**attempt)
                    self.log.info(f"    HTTP {e.code}, reintento en {wait}s")
                    time.sleep(wait)
                    continue
                raise AzureError(e.code, e.read().decode(errors="replace")[:800]) from None
            except urllib.error.URLError as e:
                if attempt < retries - 1:
                    time.sleep(5 * (attempt + 1))
                    continue
                raise AzureError(0, str(e)) from None
        raise AzureError(0, "reintentos agotados")

    def get_all(self, url: str) -> list:
        """GET con paginación estándar ARM (value + nextLink)."""
        items: list = []
        while url:
            r = self.request("GET", url)
            items.extend(r.get("value", []))
            url = r.get("nextLink")
        return items


# --------------------------------------------------------------------------- helpers

def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def write_json(path: pathlib.Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1, default=str)


def month_windows(months: int, today: dt.date) -> list[tuple[str, dt.date, dt.date]]:
    """Devuelve [(YYYY-MM, desde, hasta)] para los N meses completos previos + mes en curso."""
    windows = []
    first_this = today.replace(day=1)
    if today > first_this:
        windows.append((first_this.strftime("%Y-%m"), first_this, today - dt.timedelta(days=1)))
    cursor = first_this
    for _ in range(months):
        last_prev = cursor - dt.timedelta(days=1)
        first_prev = last_prev.replace(day=1)
        windows.append((first_prev.strftime("%Y-%m"), first_prev, last_prev))
        cursor = first_prev
    return sorted(windows)


# --------------------------------------------------------------------------- collectors

def collect_subscriptions(az: Azure, only: set[str] | None) -> list[dict]:
    subs = az.get_all("/subscriptions?api-version=2022-12-01")
    subs = [s for s in subs if s.get("state") in ("Enabled", "PastDue", "Warned")]
    if only:
        subs = [s for s in subs if s["subscriptionId"] in only]
    return subs


def arg_query(az: Azure, query: str, sub_ids: list[str], mg: str | None) -> list:
    rows: list = []
    skip = None
    while True:
        body: dict = {"query": query, "options": {"$top": 1000, "resultFormat": "objectArray"}}
        if skip:
            body["options"]["$skipToken"] = skip
        if mg:
            body["managementGroups"] = [mg]
        else:
            body["subscriptions"] = sub_ids
        r = az.request("POST", "/providers/Microsoft.ResourceGraph/resources?api-version=2022-10-01", body)
        rows.extend(r.get("data", []))
        skip = r.get("$skipToken")
        if not skip:
            return rows


def collect_resource_graph(az: Azure, log: Logger, out: pathlib.Path, sub_ids: list[str], mg: str | None) -> dict:
    counts = {}
    for kql in sorted(KQL_DIR.glob("*.kql")):
        query = "\n".join(
            line for line in kql.read_text(encoding="utf-8").splitlines() if not line.strip().startswith("//")
        ).strip()
        log.info(f"  ARG {kql.stem}")
        try:
            rows = arg_query(az, query, sub_ids, mg)
            write_json(out / "resource-graph" / f"{kql.stem}.json", rows)
            counts[kql.stem] = len(rows)
        except AzureError as e:
            log.error(f"resource-graph/{kql.stem}", e)
            counts[kql.stem] = None
    return counts


def cost_query(az: Azure, scope: str, body: dict) -> list[dict]:
    url = f"{scope}/providers/Microsoft.CostManagement/query?api-version=2023-11-01"
    rows: list = []
    cols: list[str] | None = None
    while url:
        r = az.request("POST", url, body)
        props = r.get("properties", {})
        cols = cols or [c["name"] for c in props.get("columns", [])]
        rows.extend(props.get("rows", []))
        url = props.get("nextLink")
        if url:
            time.sleep(1)
    return [dict(zip(cols or [], row)) for row in rows]


def _cost_body(kind: str, start: dt.date, end: dt.date, granularity: str, grouping: list[str], metric: str) -> dict:
    agg = {"totalCost": {"name": metric, "function": "Sum"}}
    if metric == "Cost":
        agg["totalCostUSD"] = {"name": "CostUSD", "function": "Sum"}
    return {
        "type": kind,
        "timeframe": "Custom",
        "timePeriod": {"from": f"{start}T00:00:00Z", "to": f"{end}T23:59:59Z"},
        "dataset": {
            "granularity": granularity,
            "aggregation": agg,
            "grouping": [{"type": "Dimension", "name": g} for g in grouping],
        },
    }


def safe_cost_query(az: Azure, scope: str, kind, start, end, granularity, grouping) -> list[dict]:
    """Intenta con la métrica moderna (Cost/CostUSD) y cae a PreTaxCost en ofertas legacy."""
    last: Exception | None = None
    for metric in ("Cost", "PreTaxCost"):
        try:
            return cost_query(az, scope, _cost_body(kind, start, end, granularity, grouping, metric))
        except AzureError as e:
            last = e
            if e.status != 400:
                raise
    raise last  # type: ignore[misc]


def collect_costs(az: Azure, log: Logger, out: pathlib.Path, subs: list[dict], months: int, today: dt.date) -> None:
    windows = month_windows(months, today)
    full_months = [w for w in windows if w[0] != today.strftime("%Y-%m")]
    last_full = full_months[-1] if full_months else windows[-1]
    daily_start = today - dt.timedelta(days=90)

    for s in subs:
        sid, name = s["subscriptionId"], s.get("displayName", "")
        scope = f"/subscriptions/{sid}"
        base = out / "costos" / sid
        log.info(f"  Costos {name} ({sid})")

        jobs = []
        for label, start, end in windows:
            jobs.append((f"mensual-servicio-rg/{label}", "ActualCost", start, end, "None", ["ServiceName", "ResourceGroupName"]))
        jobs += [
            ("diario-90d-por-servicio", "ActualCost", daily_start, today - dt.timedelta(days=1), "Daily", ["ServiceName"]),
            (f"top-recursos/{last_full[0]}", "ActualCost", last_full[1], last_full[2], "None", ["ResourceId", "ResourceType"]),
            (f"medidores/{last_full[0]}", "ActualCost", last_full[1], last_full[2], "None", ["MeterCategory", "MeterSubcategory"]),
            (f"modelo-precio-amortizado/{last_full[0]}", "AmortizedCost", last_full[1], last_full[2], "None", ["PricingModel", "ChargeType"]),
            (f"region/{last_full[0]}", "ActualCost", last_full[1], last_full[2], "None", ["ResourceLocation", "ServiceName"]),
        ]
        for label, kind, start, end, gran, grouping in jobs:
            try:
                rows = safe_cost_query(az, scope, kind, start, end, gran, grouping)
                write_json(base / f"{label}.json", {"subscriptionId": sid, "subscriptionName": name, "from": str(start), "to": str(end), "type": kind, "rows": rows})
            except AzureError as e:
                log.error(f"costos/{sid}/{label}", e)
                if e.status in (401, 403):
                    break  # sin permisos de costos en esta suscripción
            time.sleep(2)  # Cost Management tiene límites de cuota estrictos

        try:
            budgets = az.get_all(f"{scope}/providers/Microsoft.Consumption/budgets?api-version=2023-05-01")
            write_json(base / "presupuestos.json", budgets)
        except AzureError as e:
            log.error(f"presupuestos/{sid}", e)


def collect_commitments(az: Azure, log: Logger, out: pathlib.Path) -> None:
    targets = {
        "reservas": "/providers/Microsoft.Capacity/reservationOrders?api-version=2022-11-01",
        "savings-plans": "/providers/Microsoft.BillingBenefits/savingsPlanOrders?api-version=2022-11-01",
        "cuentas-facturacion": "/providers/Microsoft.Billing/billingAccounts?api-version=2024-04-01",
    }
    for name, url in targets.items():
        log.info(f"  {name}")
        try:
            write_json(out / "compromisos" / f"{name}.json", az.get_all(url))
        except AzureError as e:
            log.error(f"compromisos/{name}", e)


def collect_metrics(az: Azure, log: Logger, out: pathlib.Path, inventory: list[dict], days: int) -> int:
    end = utcnow().replace(microsecond=0)
    start = end - dt.timedelta(days=days)
    timespan = f"{start:%Y-%m-%dT%H:%M:%SZ}/{end:%Y-%m-%dT%H:%M:%SZ}"
    targets = []
    for r in inventory:
        rtype = (r.get("type") or "").lower()
        if rtype not in METRICS:
            continue
        if rtype == "microsoft.sql/servers/databases" and r.get("name") == "master":
            continue
        if rtype == "microsoft.compute/virtualmachines":
            state = (((r.get("properties") or {}).get("extended") or {}).get("instanceView") or {}).get("powerState") or {}
            if state.get("code") and state.get("code") != "PowerState/running":
                continue
        targets.append(r)

    log.info(f"  {len(targets)} recursos con métricas a consultar ({days} días)")
    results = []
    for i, r in enumerate(targets, 1):
        rtype = r["type"].lower()
        names = ",".join(METRICS[rtype])
        qs = urllib.parse.urlencode(
            {
                "api-version": "2018-01-01",
                "metricnames": names,
                "timespan": timespan,
                "interval": "P1D",
                "aggregation": "Average,Maximum",
            }
        )
        try:
            data = az.request("GET", f"{r['id']}/providers/Microsoft.Insights/metrics?{qs}")
            series = {}
            for m in data.get("value", []):
                pts = [p for ts in m.get("timeseries", []) for p in ts.get("data", [])]
                avgs = [p["average"] for p in pts if p.get("average") is not None]
                maxs = [p["maximum"] for p in pts if p.get("maximum") is not None]
                series[m["name"]["value"]] = {
                    "unit": m.get("unit"),
                    "avg": sum(avgs) / len(avgs) if avgs else None,
                    "max": max(maxs) if maxs else None,
                    "p95_daily_avg": sorted(avgs)[int(0.95 * (len(avgs) - 1))] if avgs else None,
                    "days_with_data": len(avgs),
                }
            results.append({"id": r["id"], "type": rtype, "name": r.get("name"), "metrics": series})
        except AzureError as e:
            log.error(f"metricas/{r.get('name')}", e)
        if i % 25 == 0:
            log.info(f"    {i}/{len(targets)}")
    write_json(out / "metricas" / f"utilizacion-{days}d.json", {"timespan": timespan, "resources": results})
    return len(results)


# --------------------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description="Recolector de solo lectura de Azure para el assessment de Synapptica.")
    ap.add_argument("--out", help="Directorio de salida (default: data/snapshots/<fecha>)")
    ap.add_argument("--subscriptions", help="IDs de suscripción separados por coma (default: todas las accesibles)")
    ap.add_argument("--management-group", help="Ejecutar Resource Graph a nivel de management group")
    ap.add_argument("--months", type=int, default=6, help="Meses completos de histórico de costos (default 6, máx. 12)")
    ap.add_argument("--metrics-days", type=int, default=30, help="Días de métricas de utilización (default 30)")
    ap.add_argument("--skip-costs", action="store_true")
    ap.add_argument("--skip-metrics", action="store_true")
    ap.add_argument("--no-tar", action="store_true", help="No generar el .tar.gz")
    ap.add_argument("--auth", choices=["cli", "proxy"], default="cli",
                    help="cli: token de `az login` (default). proxy: el proxy del entorno inyecta el token (sesiones cloud de Claude)")
    args = ap.parse_args()

    today = dt.date.today()
    out = pathlib.Path(args.out) if args.out else REPO_ROOT / "data" / "snapshots" / today.isoformat()
    out.mkdir(parents=True, exist_ok=True)
    log = Logger(out / "errores.log")
    az = Azure(log, args.auth)
    az.token()

    started = time.time()
    log.info(f"Snapshot -> {out}")
    only = set(args.subscriptions.split(",")) if args.subscriptions else None

    log.info("1/5 Suscripciones")
    subs = collect_subscriptions(az, only)
    write_json(out / "meta" / "suscripciones.json", subs)
    if not subs:
        log.info("No hay suscripciones accesibles con esta identidad.")
        return 1
    sub_ids = [s["subscriptionId"] for s in subs]
    log.info(f"  {len(subs)} suscripciones")

    log.info("2/5 Azure Resource Graph")
    arg_counts = collect_resource_graph(az, log, out, sub_ids, args.management_group)

    if not args.skip_costs:
        log.info("3/5 Cost Management")
        collect_costs(az, log, out, subs, min(max(args.months, 1), 12), today)
    log.info("4/5 Reservas / Savings Plans / Facturación")
    collect_commitments(az, log, out)

    n_metrics = 0
    if not args.skip_metrics:
        log.info("5/5 Métricas de utilización")
        inv_path = out / "resource-graph" / "inventario-recursos.json"
        inventory = json.loads(inv_path.read_text(encoding="utf-8")) if inv_path.exists() else []
        n_metrics = collect_metrics(az, log, out, inventory, args.metrics_days)

    manifest = {
        "tool_version": VERSION,
        "generated_utc": f"{utcnow():%Y-%m-%dT%H:%M:%SZ}",
        "tenant_id": az.tenant_id,
        "subscriptions": len(subs),
        "resource_graph_rows": arg_counts,
        "metrics_resources": n_metrics,
        "cost_months": args.months if not args.skip_costs else 0,
        "errors": log.errors,
        "duration_s": round(time.time() - started),
    }
    write_json(out / "manifest.json", manifest)

    if not args.no_tar:
        tar_path = out.parent / f"{out.name}.tar.gz"
        with tarfile.open(tar_path, "w:gz") as tar:
            tar.add(out, arcname=out.name)
        log.info(f"Archivo: {tar_path}")

    log.info(f"Listo en {manifest['duration_s']}s con {log.errors} errores (ver errores.log).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
