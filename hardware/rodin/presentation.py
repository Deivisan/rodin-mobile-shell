"""Contrato offline de apresentação; não coleta dados, abre device ou autoriza ações."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAX_AGE_MS = 15_000  # máximo após a verificação do produtor; não é intervalo de polling


def strict_json(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("chave JSON duplicada")
    return obj


def read_json(path):
    def reject(value):
        raise ValueError("constante JSON inválida: " + value)
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=strict_json, parse_constant=reject)


def validate_references(catalog):
    """Complementa catalog.schema.json: exclusividade e fontes de cada conclusão."""
    sources = catalog["sources"]
    seen = set()
    for cap in catalog["capabilities"]:
        cid = cap["id"]
        if cid in seen:
            raise ValueError("id duplicado: " + cid)
        seen.add(cid)
        kinds = {sources[s]["kind"] for s in cap["sources"]}
        if cap["native_status"] == "pass" and not kinds & {"port-issue", "port-receipt-or-audit"}:
            raise ValueError("pass sem prova nativa: " + cid)
        if cap["native_status"] == "unsupported" and not (cap["scope"] == "sku" and "product-spec" in kinds):
            raise ValueError("ausência de projeto sem SKU e prova de fábrica: " + cid)


def nonnegative_int(n):
    return type(n) is int and n >= 0


# Host readings can be displayed in an isolated shell on this device; they never
# prove that the shell is driving a physical seat, powering a panel or doing 3D.
HOST_READOUTS = frozenset({"display.brightness_read", "power.battery_level", "thermal.sensor", "wifi.link"})


def classify(catalog, snapshot, *, now_ms, epoch, host_readonly=False):
    """snapshot normalizado do mediador; now_ms e epoch independentes (mesmo relógio de boot)."""
    if not nonnegative_int(now_ms) or not isinstance(epoch, str) or not epoch.strip():
        raise ValueError("relógio/contexto do consumidor inválidos")
    if not isinstance(snapshot, dict):
        raise ValueError("snapshot precisa ser um objeto")
    validate_references(catalog)
    target = catalog["target"]
    identity = snapshot.get("identity")
    right_target = isinstance(identity, dict) and all(
        identity.get(k) == target[k] for k in ("codename", "soc", "kernel_base", "cohort_tag"))
    right_boot = (right_target and identity.get("platform") == "arch-native"
                  and snapshot.get("epoch") == epoch)
    host = host_readonly is True and snapshot.get("seat") == "host-readonly"
    rows = snapshot.get("observations")
    results = []
    for cap in catalog["capabilities"]:
        cid, state = cap["id"], cap["native_status"]
        result = {"id":cid, "show":False, "reason":"unknown_target"}
        results.append(result)
        if not right_boot or (not host and snapshot.get("seat") != "physical"):
            continue
        if state == "unsupported":
            result["reason"] = ("absent_by_design" if identity.get("product") == "poco-x7-pro-global"
                                else "unknown_variant")
            continue
        # SKU-level data cannot be imported from a different/unknown regional variant.
        if cap["scope"] == "sku" and identity.get("product") != "poco-x7-pro-global":
            result["reason"] = "unknown_variant"
            continue
        if state != "pass":
            result["reason"] = state
            continue
        if host and cid not in HOST_READOUTS:
            result["reason"] = "no_host_readonly_provider"
            continue
        obs = rows.get(cid) if isinstance(rows, dict) else None
        if not isinstance(obs, dict) or obs.get("epoch") != epoch or obs.get("origin") != "native":
            result["reason"] = "no_current_native_evidence"
            continue
        ts = obs.get("observed_ms")
        if not nonnegative_int(ts) or not 0 <= now_ms - ts <= MAX_AGE_MS:
            result["reason"] = "invalid_or_stale_time"
            continue
        facts = obs.get("facts")
        if not isinstance(facts, dict) or any(facts.get(k) is not True for k in cap["require"]):
            result["reason"] = "missing_or_invalid_fact"
            continue
        result.update(show=True, reason="current_predicates_met")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", help="JSON local normalizado (fixture ou recibo sanitizado)")
    parser.add_argument("--epoch", required=True, help="geração da sessão/boot esperada pelo consumidor")
    parser.add_argument("--now-ms", type=int, required=True, help="relógio monotônico esperado, em ms")
    args = parser.parse_args()
    try:
        result = classify(read_json(ROOT/"catalog.json"), read_json(args.snapshot), now_ms=args.now_ms, epoch=args.epoch)
    except (OSError, ValueError, KeyError, TypeError) as err:
        parser.exit(2, f"entrada recusada: {err}\n")
    print(json.dumps({"reference_only":True,"authorizes_actions":False,"presentation":result},ensure_ascii=False))


if __name__ == "__main__":
    main()
