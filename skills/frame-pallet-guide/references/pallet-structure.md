---
quadrant: reference
uid: 313fe3d5  # NO LEETSPEAK
---

# Pallet Structure & Configuration

Standard file layout, Config trait patterns, Cargo.toml conventions, and no_std compliance for FRAME pallets.

---

## File Layout

| File | Purpose | Required |
| :--- | :------ | :------- |
| `lib.rs` | Main pallet: Config, Pallet struct, Events, Errors, Storage, Calls, Hooks | REQUIRED |
| `types.rs` | Custom types, enums, structs with derives | Optional |
| `mock.rs` | Mock runtime for unit tests | REQUIRED |
| `tests.rs` | Unit tests (or `tests/` directory for large pallets) | REQUIRED |
| `benchmarking.rs` | Benchmark definitions (feature-gated) | REQUIRED |
| `weights.rs` | Auto-generated weight functions | REQUIRED |
| `extension.rs` | Transaction extensions | Optional |
| `migration.rs` | Storage migrations | Optional |

**Individuality SDK convention:** Pallet crate names use `indiv-pallet-{name}` (kebab-case). Context constants use `pop:polkadot.network/{context}` (32 bytes, space-padded).

---

## Cargo.toml

```toml
[package]
name = "indiv-pallet-my-pallet"
version.workspace = true
authors.workspace = true
edition.workspace = true
license.workspace = true

[dependencies]
# ALL dependencies MUST use default-features = false
frame-support = { workspace = true, default-features = false }
frame-system = { workspace = true, default-features = false }
sp-runtime = { workspace = true, default-features = false }
codec = { workspace = true, default-features = false }
scale-info = { workspace = true, default-features = false, features = ["derive"] }

[dev-dependencies]
sp-io = { workspace = true }

[features]
default = ["std"]
std = [
  "frame-support/std",
  "frame-system/std",
  "sp-runtime/std",
  "codec/std",
  "scale-info/std",
]
runtime-benchmarks = [
  "frame-support/runtime-benchmarks",
  "frame-system/runtime-benchmarks",
]
try-runtime = [
  "frame-support/try-runtime",
  "frame-system/try-runtime",
]
```

**Rules:**
- ALL dependencies: `default-features = false`
- Three feature flags REQUIRED: `std`, `runtime-benchmarks`, `try-runtime`
- `default = ["std"]` REQUIRED
- ALL dependency std features propagated in `std` feature list

---

## no_std Header

```rust
#![cfg_attr(not(feature = "std"), no_std)]

extern crate alloc;
use alloc::vec::Vec;
```

- NEVER use `std::collections::HashMap` — use `BTreeMap` from `alloc`
- NEVER use `std::vec::Vec` — use `alloc::vec::Vec`

---

## Config Trait

```rust
#[pallet::config]
pub trait Config: frame_system::Config {
    /// Runtime event type.
    type RuntimeEvent: From<Event<Self>> + IsType<<Self as frame_system::Config>::RuntimeEvent>;

    /// Weight information for extrinsics.
    type WeightInfo: WeightInfo;

    /// Constants MUST use #[pallet::constant]
    #[pallet::constant]
    type MaxItems: Get<u32>;

    /// Loose coupling via trait bounds (PREFERRED over tight coupling)
    type Currency: fungible::Inspect<Self::AccountId> + fungible::Mutate<Self::AccountId>;

    /// PoP personhood origin (Individuality SDK specific)
    type EnsurePerson: EnsureOriginWithArg<OriginFor<Self>, Context, Success = Alias>
        + CountedMembers;
}
```

**Loose vs tight coupling:**
- Loose: `type Currency: fungible::Mutate<Self::AccountId>` — dependency injected at runtime config
- Tight: `trait Config: pallet_balances::Config` — hardcoded dependency
- PREFER loose coupling unless extending another pallet

---

## Pallet Struct

```rust
const STORAGE_VERSION: StorageVersion = StorageVersion::new(0);

#[pallet::pallet]
#[pallet::storage_version(STORAGE_VERSION)]
pub struct Pallet<T>(_);
```

- MUST include `#[pallet::storage_version]` for migration tracking
- Version starts at 0, increments with each storage migration

---

## Type Aliases

```rust
pub type BalanceOf<T> =
    <<T as Config>::Currency as fungible::Inspect<<T as frame_system::Config>::AccountId>>::Balance;
```

- Define outside the pallet module
- Reduce verbosity in storage and extrinsic signatures

---

## Common Imports

```rust
use frame_support::{
    pallet_prelude::*,
    traits::{Currency, Get, fungible},
    BoundedVec, PalletId,
};
use frame_system::pallet_prelude::*;
use sp_runtime::{
    traits::{Zero, Saturating, CheckedAdd, CheckedMul},
    DispatchError, DispatchResult, Percent,
};
use codec::{Encode, Decode, MaxEncodedLen};
use scale_info::TypeInfo;
```

---

## FORBIDDEN

- Missing `#![cfg_attr(not(feature = "std"), no_std)]` header
- Dependencies without `default-features = false`
- Missing std feature propagation
- Tight coupling when loose coupling suffices
- Missing `#[pallet::storage_version]`
- Missing `#[pallet::call_index(n)]` on extrinsics
