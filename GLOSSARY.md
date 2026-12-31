# Classic Optimization Benchmarks

A showcase of readable GAMSPy models for problems from well-known optimization benchmark libraries. These terms fix what is being counted, modeled and checked.

## Language

### What we model

**Library**:
A published collection of benchmark problems and instances maintained by someone else, such as TSPLIB or COPS.
_Avoid_: Suite, dataset, benchmark set

**Problem**:
One mathematical question that one or more libraries pose. If a single formulation covers the question in two libraries, it is one problem, whatever file formats they use. Progress is counted in problems.
_Avoid_: Model, benchmark, application, problem class

**Formulation**:
One way of expressing a problem mathematically. A problem can have several.
_Avoid_: Version, variant, model

**Instance**:
One concrete case of a problem, given by a data set or, where a library has no data files, by a size.
_Avoid_: Example, dataset, test case

**Default instance**:
The instance a reader gets when running a model with no arguments.

**Test instance**:
The instance whose result is checked against a reference value. It can be the default instance.
_Avoid_: CI instance

**Application area**:
MINLPLib's label for what an instance is used for. It helps find candidate problems and is never counted.
_Avoid_: Problem, category, family

**Source data**:
The structured data an instance was originally defined by. A flattened list of variables and equations is not source data.
_Avoid_: Raw data, instance file

### How we know a model is right

**Reference value**:
The objective value or range that an instance's result is checked against. It is published, proven, computed or bounded.
_Avoid_: Expected value, target, known optimum

**Published value**:
A reference value taken from the library or a cited paper.

**Proven value**:
A reference value from our own solve, with optimality proven by the solver, or by a check in the test if the problem is convex.

**Computed value**:
A reference value that we compute without the model, such as from a formula for the exact solution.

**Bounded value**:
A reference range derived from known mathematical bounds, used when no published or proven value exists.

### Status

**Done**:
A problem whose model has passed its test and its review.
_Avoid_: Complete, finished, implemented

**Blocked**:
A problem that can't be done, with the reason recorded.
_Avoid_: Skipped, dropped, failed
