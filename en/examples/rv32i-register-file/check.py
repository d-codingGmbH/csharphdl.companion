#!/usr/bin/env python3
"""EX-117: a bounded, binary host model of LP-02's register bank."""
import json
from pathlib import Path


class InvalidInput(ValueError):
    pass


def uint(value, max_value, name):
    if type(value) is not int or not 0 <= value <= max_value:
        raise InvalidInput(name)
    return value


class RegisterBank:
    def __init__(self, fault=None):
        # Fixture starts immediately after a successful synchronous reset.
        self.words = [0] * 32
        self.reset = False
        self.enable = False
        self.destination = 0
        self.data = 0
        self.fault = fault

    def drive(self, reset, enable, destination, data):
        if type(reset) is not bool or type(enable) is not bool:
            raise InvalidInput("reset and enable must be binary booleans")
        uint(destination, 31, "register address")
        uint(data, 0xffffffff, "32-bit data")
        self.reset, self.enable = reset, enable
        self.destination, self.data = destination, data

    def read(self, address):
        uint(address, 31, "register address")
        if (self.fault == "combinational_bypass" and self.enable and
                self.destination == address and address != 0):
            return self.data
        if address == 0 and self.fault != "writable_x0":
            return 0
        return self.words[address]

    def active_edge(self):
        if self.reset:
            if self.fault == "partial_reset":
                self.words[1] = 0
            else:
                self.words = [0] * 32
            if self.fault != "write_over_reset":
                return
        if self.enable or self.fault == "ignore_enable":
            dest = self.destination
            if self.fault == "aliased_address" and dest == 12:
                dest = 3
            if dest != 0 or self.fault == "writable_x0":
                self.words[dest] = self.data


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run_case(case, fault=None):
    bank = RegisterBank(fault=fault)
    observations = []
    for action in case['actions']:
        if action['op'] == 'drive':
            bank.drive(action['reset'], action['enable'], action['destination'], action['data'])
        elif action['op'] == 'edge':
            bank.active_edge()
        elif action['op'] == 'read':
            observations.append(bank.read(action['address']))
        else:
            raise InvalidInput("unknown test operation")
    return observations


def main():
    data = json.loads(Path(__file__).with_name('expected-values.json').read_text(encoding='utf-8'))
    cases = {case['name']: case for case in data['cases']}
    require(len(cases) == len(data['cases']), 'duplicate case')
    for name, case in cases.items():
        actual = run_case(case)
        require(actual == case['expected'], f'{name}: {actual} != {case["expected"]}')
    for mutant in data['mutations']:
        case = cases[mutant['case']]
        actual = run_case(case, mutant['fault'])
        require(actual == mutant['wrong'], f'unexpected mutation result: {mutant} actual={actual}')
        require(actual != case['expected'], f'mutant escaped: {mutant}')

    invalid = [
        lambda: RegisterBank().read(-1),
        lambda: RegisterBank().read(32),
        lambda: RegisterBank().read(True),
        lambda: RegisterBank().read('X'),
        lambda: RegisterBank().drive(False, True, -1, 0),
        lambda: RegisterBank().drive(False, True, 32, 0),
        lambda: RegisterBank().drive(False, True, 1, -1),
        lambda: RegisterBank().drive(False, True, 1, 0x100000000),
        lambda: RegisterBank().drive(False, True, 1, None),
        lambda: RegisterBank().drive(False, True, 1, 'X'),
        lambda: RegisterBank().drive(False, True, 1, True),
        lambda: RegisterBank().drive('X', True, 1, 0),
        lambda: RegisterBank().drive(False, 'X', 1, 0),
        lambda: RegisterBank().drive(0, True, 1, 0),
    ]
    for index, action in enumerate(invalid):
        try:
            action()
        except InvalidInput:
            continue
        raise RuntimeError(f'invalid input accepted: {index}')
    print(f"EX-117: {len(cases)} fixed cases, {len(data['mutations'])} killed mutations, {len(invalid)} rejected inputs")


if __name__ == '__main__':
    main()
