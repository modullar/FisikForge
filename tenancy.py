"""Dataset-level tenant scoping: the default tenant uses plain names, others '<tenant>__<name>'."""
import re

import memory

DEFAULT = "default"
TENANT = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,31})")


def validate(tenant):
    if not TENANT.fullmatch(tenant or ""):
        raise memory.AppError("Tenant must be 1 to 32 characters: a-z, 0-9 and '-'.")
    return tenant


def dataset(name, tenant=DEFAULT):
    validate(tenant)
    return name if tenant == DEFAULT else f"{tenant}__{name}"


def datasets(names, tenant=DEFAULT):
    return [dataset(n, tenant) for n in names]
