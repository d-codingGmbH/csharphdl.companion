# EX-014 — Finite model comparison and bounded search

`comparison.pseudo` gives a language-neutral verification plan. `check.py` enumerates the behavior of two separately written Python models of a small binary buffer. The script runs neither the listing nor a C# HDL design or formal verification tool. Enumeration is exhaustive **for the finite host model and the particular bounds specified below**. It makes no claim about the full product or HDL models in general.

## Model, state relation and observation boundary

This abstraction of LP-01 reduces the data width from eight bits to one. Each accepted input is still complemented. State consists of two bits, `(pending, data)`. When `pending=0`, the output data is invalid. The internal `data` bit retains its value until an input is accepted. The input tuple `(reset, in_valid, in_data, out_ready)` contains four binary bits. Reset is synchronous and takes priority. It clears `pending` and suppresses input and output transfers. With reset inactive, `in_ready = !pending || out_ready`. An input transfer requires `in_valid && in_ready` and an output transfer requires `pending && out_ready`. On simultaneous transfers the receiver takes the old output, and the buffer stores the complement of the new input.

For each single-step comparison, the two models start in **identical internal bit states**. The check compares `in_ready`, `out_valid`, the output value when valid, input acceptance, the transferred output bit, and the entire next state. The latter includes the stored data bit even when the data is invalid. This concrete identity relation tests more than agreement on valid inputs and outputs. Establishing equivalence between differently encoded or initialized implementations requires an appropriate state relation and observation boundary of its own.

The reference describes transitions in terms of a transaction queue. The candidate describes register updates. The expected patterns and results are specified separately from the transition code using the agreed rules. Both implementations could still agree on a misinterpretation of those rules. The input tuple is stable at each edge. The abstraction omits four-state logic, X/Z, physical time, reset release, actual simulator phases and the eight-bit target system.

## Exhaustive single-step comparison

The four states `(0,0)`, `(0,1)`, `(1,0)`, `(1,1)` and the 16 binary input tuples give `4 × 16 = 64` cases. Enumeration of the unmodified candidate produces **0 differences**. For this identity relation, a common initial state and the defined binary inputs, identical observations and identical successor states imply by induction that the two models agree for finite sequences of any length. This conclusion applies to the deterministic Python transition functions examined here. Other implementations require their own comparison.

The mutation stores the complement of an offered input bit when the buffer is full and blocked and the input is valid, even though no input is accepted. Exactly **2 of the 64** transitions differ. The first counterexample in enumeration order is as follows.

| State before edge `(pending,data)` | Input `(reset,in_valid,in_data,out_ready)` | Expected next state | Mutant next state |
| --- | --- | --- | --- |
| `(1,0)` | `(0,1,0,0)` | `(1,0)` | `(1,1)` |

Here `in_ready=0`, so the input is not accepted. The valid `0` must be held. The mutant writes `1`, the complement of the offered `0`. The first difference is in the stored next state. Before the edge, both models still present the valid output bit `0`.

## Bounded search from an empty buffer

The second check explicitly sets the abstract initial state to `(0,0)`. Physical power-up behavior is outside the model. The search enumerates all 16 input tuples independently at each edge. It compares observations and successor states along each prefix and counts reachable states of the **reference**, including its initial state. At depth 1 there are 16 prefixes and 3 reachable states. At depth 2 there are 256 additional prefixes, for 272 prefixes in total and 4 reachable states. The bounded search through depth 2 alone establishes nothing about longer sequences or a different set of initial states. Input enumeration imposes no additional general sender protocol over sequences of arbitrary length. The short witness below satisfies the hold assumption.

For the stall mutation, **no** prefix diverges through depth 1. At depth 2, **four** prefixes diverge. The first shortest witness in the fixed input order is as follows.

| Edge | Reference and candidate state before edge | `(reset,in_valid,in_data,out_ready)` | Reference after edge | Mutant after edge |
| ---: | --- | --- | --- | --- |
| 0 | `(0,0)` | `(0,1,0,0)` | `(1,1)` | `(1,1)` |
| 1 | `(1,1)` | `(0,1,1,0)` | `(1,1)` | `(1,0)` |

At edge 0 the buffer accepts `0` and stores its complement `1`. The sender can then offer a new word, `1`. At edge 1 the buffer is full and blocked. It does not accept this word. The sender would have to hold it until acceptance or coordinated reset. The trace ends here. The mutant changes the stored bit despite the stall. The absence of differences through depth 1 was therefore insufficient to establish correctness.

## Running the checks and interpreting their status

Use Python 3.9 or later. Run these commands from the edition root.

```sh
python3 examples/formal/check.py
python3 examples/formal/check.py --inject-fault stall
python3 examples/formal/check.py --bounded-only --inject-fault stall --depth 1
python3 examples/formal/check.py --bounded-only --inject-fault stall --depth 2
```

The first command reports 0 differences across all 64 single steps and 0 divergent prefixes at depth 2, then exits with code 0. The second reports 2 differing transitions and 4 divergent prefixes, prints a counterexample for each check and exits with code 1. The third finds no counterexample for the deliberately faulty model at depth 1. Its exit code 0 applies to that **bounded search result**. The fourth finds the witness at depth 2 and exits with code 1. A successful bounded run gives no general proof that the design is fault-free.

A formal tool might report `proved`, `refuted` or `unknown`. Their meanings depend on the tool, assumptions and verification procedure that actually completed. Here `unknown` is only an example of a possible result from a different tool. The example does not simulate solver status or treat a timeout or missing result as `unknown` or as a proof. A verification claim about C# HDL needs an actual implementation, documented language, model, tool and observation assumptions, and recorded results from those checks.
