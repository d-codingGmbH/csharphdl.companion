#!/usr/bin/env python3
"""Check a bounded LP-02 execution-environment contract, not an ISA emulator."""
import json
from pathlib import Path


class InvalidInput(ValueError):
    pass


def integer(value, lower, upper, name):
    if type(value) is not int or not lower <= value <= upper:
        raise InvalidInput(name)
    return value


class Environment:
    """Observable transactions; no instruction decoding, pipeline, CSR or RTL."""

    def __init__(self, *, memory_profile="rom-ram", byte_order="little", harts=1,
                 buffered=False, fault=None):
        if (memory_profile != "rom-ram" or byte_order != "little" or
                type(harts) is not int or harts != 1 or buffered is not False):
            raise InvalidInput("unsupported environment configuration")
        self.fault = fault
        self.pc = 0
        self.reg = [0] * 32
        self.mem = {0: 0x13, 1: 0, 2: 0, 3: 0,
                    0x10000000: 0x78, 0x10000001: 0x56,
                    0x10000002: 0x34, 0x10000003: 0x12,
                    0x1000fffe: 0xaa, 0x1000ffff: 0xbb}
        self.events = []
        self.read_count = 0  # An explicit observation side effect of this EEI.

    def write_reg(self, index, value):
        integer(index, 0, 31, "register")
        integer(value, 0, 0xffffffff, "register value")
        if index != 0 or self.fault == "writable_x0":
            self.reg[index] = value

    def reset_at_active_edge(self):
        # The caller identifies the sampled active edge; this is not a clock simulator.
        self.pc = 0
        if self.fault != "reset_keeps_registers":
            self.reg = [0] * 32
        result = {"kind": "reset", "pc": self.pc}
        self.events.append(result.copy())
        return result

    def region(self, address, size, operation):
        end = address + size - 1
        if self.fault == "wrap_address":
            address &= 0xffff
            end = address + size - 1
        if 0 <= address and end <= 0xffff:
            return operation != "store" or self.fault == "write_rom"
        return 0x10000000 <= address and end <= 0x1000ffff and operation != "fetch"

    def access(self, operation, pc, address, size, register=None):
        if operation not in ("load", "store", "fetch"):
            raise InvalidInput("operation")
        integer(pc, 0, 0xffffffff, "faulting PC")
        if pc % 4:
            raise InvalidInput("faulting PC is not an instruction address")
        integer(address, 0, 0xffffffff, "address")
        if type(size) is not int or size not in (1, 2, 4):
            raise InvalidInput("access size")
        if operation == "fetch" and (size != 4 or register is not None):
            raise InvalidInput("fetch profile")
        if operation != "fetch":
            integer(register, 0, 31, "register")

        # Aligned instruction fetches are modeled; branch-target misalignment is
        # an instruction-execution exception outside this environment model.
        if operation == "fetch" and address % 4:
            raise InvalidInput("fetch profile requires an aligned address")
        if operation == "load" and register == 0 and self.fault == "skip_x0_load":
            return {"kind": "skipped"}

        if operation != "fetch" and address % size and self.fault != "allow_misaligned":
            cause = operation + "-address-misaligned"
        elif not self.region(address, size, operation):
            cause = ("instruction" if operation == "fetch" else operation) + "-access-fault"
        else:
            cause = None
        if cause:
            result = {"kind": "trap", "pc": pc, "cause": cause, "address": address}
            self.events.append(result.copy())
            return result

        if operation == "store":
            value = self.reg[register] & ((1 << (size * 8)) - 1)
            if self.fault != "defer_store_past_fence":
                for offset in range(size):
                    shift = (size - 1 - offset if self.fault == "big_endian" else offset) * 8
                    self.mem[address + offset] = (value >> shift) & 0xff
            result = {"kind": "write", "address": address, "size": size, "value": value}
        else:
            if operation == "load":
                self.read_count += 1
            data = [self.mem.get(address + offset, 0) for offset in range(size)]
            byte_order = "big" if self.fault == "big_endian" else "little"
            value = int.from_bytes(bytes(data), byte_order)
            result = {"kind": "fetch" if operation == "fetch" else "read",
                      "address": address, "size": size, "value": value}
            if operation == "load":
                self.write_reg(register, value)
        self.events.append(result.copy())
        return result

    def fence(self, predecessor, successor, variant):
        if variant not in ("FENCE", "FENCE.TSO"):
            raise InvalidInput("fence variant")
        if type(predecessor) is not str or type(successor) is not str:
            raise InvalidInput("fence sets")
        if predecessor not in ("R", "W", "RW") or successor not in ("R", "W", "RW"):
            raise InvalidInput("fence sets")
        if variant == "FENCE.TSO" and (predecessor != "RW" or successor != "RW"):
            raise InvalidInput("FENCE.TSO encoding")
        # This particular single-hart, immediate-memory profile orders all
        # its accesses; FENCE.TSO can thus implement the stronger RW,RW order.
        result = {"kind": "fence", "variant": variant,
                  "before": predecessor, "after": successor}
        if self.fault != "omit_fence":
            self.events.append(result.copy())
        return result


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def run_case(case, fault=None):
    env = Environment(fault=fault)
    initial_pc = env.pc
    results = []
    for action in case["actions"]:
        op = action["op"]
        if op == "set":
            env.write_reg(action["reg"], action["value"])
            results.append({"kind": "set", "register": action["reg"],
                            "actual": env.reg[action["reg"]]})
        elif op == "seed_pc":
            env.pc = integer(action["value"], 0, 0xffffffff, "test seed PC")
            if env.pc % 4:
                raise InvalidInput("test seed PC alignment")
            results.append({"kind": "seed_pc", "actual": env.pc})
        elif op == "reset":
            results.append(env.reset_at_active_edge())
        elif op == "fence":
            results.append(env.fence(action["before"], action["after"], action["variant"]))
        else:
            results.append(env.access(op, action["pc"], action["address"], action["size"],
                                      action.get("reg")))
    registers = {str(i): env.reg[i] for i in case.get("registers", [])}
    memory = {str(i): env.mem.get(i, 0) for i in case.get("memory", [])}
    actual = {"results": results, "events": env.events, "registers": registers, "memory": memory}
    if case.get("observe_read_count"):
        actual["read_count"] = env.read_count
    if case.get("observe_reset_pc"):
        actual["reset_pc"] = initial_pc
    return actual


def main():
    fixture = json.loads(Path(__file__).with_name("expected-values.json").read_text(encoding="utf-8"))
    cases = {case["name"]: case for case in fixture["cases"]}
    check(len(cases) == len(fixture["cases"]), "duplicate case name")
    for name, case in cases.items():
        actual = run_case(case)
        check(actual == case["expected"], f"{name}: {actual!r} != {case['expected']!r}")

    for mutation in fixture["mutations"]:
        case = cases[mutation["case"]]
        actual = run_case(case, mutation["fault"])
        check(actual != case["expected"], f"mutation escaped: {mutation}")
        check(actual[mutation["field"]] == mutation["wrong"], f"unexpected mutation result: {mutation}")

    invalid = [
        lambda: Environment(memory_profile="unified"),
        lambda: Environment(byte_order="big"),
        lambda: Environment(harts=2),
        lambda: Environment(harts=True),
        lambda: Environment(buffered=True),
        lambda: Environment().access("load", 0, -1, 1, 1),
        lambda: Environment().access("load", 0, 0x100000000, 1, 1),
        lambda: Environment().access("load", 0, 0, 3, 1),
        lambda: Environment().access("load", 2, 0, 1, 1),
        lambda: Environment().access("load", 0, 0, 1, 32),
        lambda: Environment().access("fetch", 0, 2, 4),
        lambda: Environment().write_reg(1, 0x100000000),
        lambda: Environment().fence("I", "W", "FENCE"),
        lambda: Environment().fence("R", "W", "FENCE.TSO"),
    ]
    for index, action in enumerate(invalid):
        try:
            action()
        except InvalidInput:
            continue
        raise RuntimeError(f"invalid input accepted: {index}")
    print(f"EX-115: {len(cases)} fixed cases, {len(fixture['mutations'])} killed mutations, "
          f"{len(invalid)} rejected invalid configurations/inputs")


if __name__ == "__main__":
    main()
