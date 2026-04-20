---
quadrant: reference
uid: 860ea5d1  # NO LEETSPEAK
---

# Storage Patterns & Type Safety

Storage types, hasher selection, bounded collections, arithmetic safety, and determinism rules for FRAME pallets.

---

## Storage Types

| Type | Use Case | Example |
| :--- | :------- | :------ |
| `StorageValue<_, T>` | Single item per pallet (config, counter, status) | `TotalIssuance`, `RoundCount` |
| `StorageMap<_, Hasher, K, V>` | Key-value pairs | `Balances`, `Rounds` |
| `StorageDoubleMap<_, H1, K1, H2, K2, V>` | Two-level indexing | `Votes(round, voter)`, `Contributions(round, project)` |
| `CountedStorageMap` | Map with automatic count tracking | When `len()` needed without iteration |
| `StorageNMap` | 3+ key levels | Rare — evaluate if DoubleMap suffices |

---

## Hasher Selection

| Hasher | When to Use | Properties |
| :----- | :---------- | :--------- |
| `Blake2_128Concat` | DEFAULT — user-controlled keys (AccountId, aliases) | Cryptographic + transparent (key recoverable) |
| `Twox64Concat` | Internal counters, indices (NOT user-controlled) | Fast, transparent, NOT cryptographic |
| `Identity` | Key is already a hash | Zero-cost, transparent |

- MUST use transparent hashers (`*Concat` or `Identity`) for iterable maps
- NEVER use `Blake2_256` (opaque) if iteration or key recovery needed
- NEVER use `Identity` or `Twox64Concat` for user-controlled keys — enables DoS

---

## QueryKind

| Kind | Returns | Use When |
| :--- | :------ | :------- |
| `OptionQuery` (default) | `Option<V>` | Distinguish "empty" from "default value" |
| `ValueQuery` | `V` (default if absent) | Counters, tallies, boolean-like existence |
| `ResultQuery` | `Result<V, E>` | Error on missing value |

```rust
// ✅ Counter with ValueQuery — default 0
pub type RoundCount<T> = StorageValue<_, u32, ValueQuery>;

// ✅ User data with OptionQuery — distinguish "no entry" from "zero balance"
pub type UserData<T> = StorageMap<_, Blake2_128Concat, T::AccountId, UserInfo, OptionQuery>;
```

**FORBIDDEN:**
- `StorageValue<_, Option<u32>>` — redundant Option wrapping
- `StorageValue<_, Option<u32>, ValueQuery>` — nonsensical combination

---

## Bounded Collections

ALL storage MUST implement `MaxEncodedLen`. Unbounded types FORBIDDEN in production.

```rust
// ✅ Bounded vector
pub type Proposals<T> = StorageMap<
    _, Blake2_128Concat, RoundId,
    BoundedVec<ProposalInfo, <T as Config>::MaxProposals>,
    ValueQuery,
>;

// ❌ FORBIDDEN — no upper bound
pub type Items<T> = StorageValue<_, Vec<u8>>;
```

**Right-size numeric types:**

| Max Value | Type | Bytes |
| :-------- | :--- | :---- |
| 255 | `u8` | 1 |
| 65,535 | `u16` | 2 |
| 4.2B | `u32` | 4 |
| 18.4E | `u64` | 8 |

- NEVER use `u64` for a field with max value 100 — use `u8`
- Every byte costs weight in reads, writes, and PoV proofs

---

## Boolean Storage

```rust
// ❌ Wasteful — 1 byte for boolean
pub type IsActive<T> = StorageValue<_, bool>;

// ✅ Zero bytes — existence check
pub type IsActive<T> = StorageValue<_, ()>;
// Check: IsActive::<T>::exists()
```

---

## Safe Arithmetic

NEVER use raw `+`, `-`, `*`, `/` on balances or quantities.

| Operation | Safe Version | Behavior on Overflow |
| :-------- | :----------- | :------------------- |
| `a + b` | `a.checked_add(&b).ok_or(Error::Overflow)?` | Returns error |
| `a + b` | `a.saturating_add(b)` | Clamps to MAX |
| `a - b` | `a.checked_sub(&b).ok_or(Error::Underflow)?` | Returns error |
| `a * b` | `a.checked_mul(&b).ok_or(Error::Overflow)?` | Returns error |
| `a / b` | `a.checked_div(&b).ok_or(Error::DivByZero)?` | Returns error |
| `a as u32` | `a.try_into().map_err(|_| Error::Conversion)?` | Returns error |

**Fixed-point for ratios:**
- `Percent`, `Permill`, `Perbill`, `PerU16` for values in [0, 1]
- NEVER use `f32`/`f64` — non-deterministic across platforms

**Integer square root** (relevant for quadratic mechanisms):
```rust
use sp_runtime::traits::IntegerSquareRoot;
let sqrt_val = amount.integer_sqrt();
```

---

## Determinism Rules

| Rule | Allowed | FORBIDDEN |
| :--- | :------ | :-------- |
| Collections | `BTreeMap`, `BTreeSet` | `HashMap`, `HashSet` (random iteration order) |
| Randomness | On-chain randomness source | `thread_rng()`, OS randomness, `SystemTime` |
| Floating point | Fixed-point types | `f32`, `f64` |
| Time | `frame_system::block_number()`, `pallet_timestamp` | `std::time::SystemTime` |
| Environment | Config constants via `Get<T>` | `std::env::var()` |

---

## Custom Types Pattern

```rust
// In types.rs
#[derive(Encode, Decode, Clone, PartialEq, Eq, RuntimeDebug, TypeInfo, MaxEncodedLen)]
pub struct RoundInfo<BlockNumber, Balance> {
    pub status: RoundStatus,
    pub start: BlockNumber,
    pub end: BlockNumber,
    pub pool: Balance,
}

#[derive(Encode, Decode, Clone, PartialEq, Eq, RuntimeDebug, TypeInfo, MaxEncodedLen)]
pub enum RoundStatus {
    Open,
    Closed,
    Finalized,
}

impl Default for RoundStatus {
    fn default() -> Self { Self::Open }
}
```

- ALL types in storage MUST derive: `Encode, Decode, TypeInfo, MaxEncodedLen`
- Add `Clone, PartialEq, Eq, RuntimeDebug` for usability
- Use generic parameters (`BlockNumber`, `Balance`) — resolved at runtime config

---

## FORBIDDEN

- Unbounded `Vec` in storage without `#[pallet::unbounded]`
- `HashMap` / `HashSet` anywhere in runtime code
- Floating point arithmetic (`f32`, `f64`)
- Raw arithmetic (`+`, `-`, `*`, `/`) on balances
- `unwrap()` without proof — use `.ok_or(Error::X)?` or `.defensive_ok_or(Error::X)?`
- Direct indexing `vec[i]` — use `.get(i).ok_or(Error::X)?`
- `Identity` hasher for user-controlled keys
- Over-sized numeric types (u64 for max-100 field)
