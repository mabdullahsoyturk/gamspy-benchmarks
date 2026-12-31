# Build models only from source data

MINLPLib and MIPLIB 2017 distribute most instances as flattened lists of variables and equations, with the original sets, tables and parameters removed. Models built from those files would be unreadable and full of hard-coded coefficients, which defeats the purpose of a showcase. We therefore include a problem only if its source data exists somewhere, even though this removes most of MINLPLib and MIPLIB from the confirmed scope.

Source data may come from models in the GAMS Model Library, with attribution. The model code and structure may not be copied or adapted, because every model here is written from the problem definition.

## Considered options

- **Allow hard-coded models for MINLPLib only.** Rejected: it would cover 113 more application areas, but with models nobody would want to read or reuse.
- **Drop MINLPLib and MIPLIB entirely.** Rejected: some problems do have source data elsewhere, such as in the GAMS Model Library.
