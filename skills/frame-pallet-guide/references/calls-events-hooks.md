---
quadrant: reference
uid: 7c29bc32  # NO LEETSPEAK
---

# Calls, Events, Errors & Hooks

Extrinsic patterns, event design, error handling, hook lifecycle, and origin checking for FRAME pallets.

---

## Extrinsic (Call) Pattern

```rust
#[pallet::call]
impl<T: Config> Pallet<T> {
    /// Documentation of what the call does.
    ///
    /// ## Parameters
    /// - `round_id`: The round to vote in.
    /// - `proposal`: Index of the proposal to vote for.
    /// - `votes`: Number of votes (cost = votes²).
    #[pallet::call_index(0)]
    #[pallet::weight(T::WeightInfo::vote())]
    pub fn vote(
        origin: OriginFor<T>,
        round_id: u32,
        proposal: u8,
        #[pallet::compact] votes: u32,
    ) -> DispatchResult {
        // 1. Origin check FIRST
        let who = ensure_signed(origin)?;
        // or: let alias = T::EnsurePerson::ensure_origin(origin, &CONTEXT)?;

        // 2. Validation
        let round = Rounds::<T>::get(round_id).ok_or(Error::<T>::RoundNotFound)?;
        ensure!(round.status == RoundStatus::Open, Error::<T>::RoundClosed);

        // 3. State mutation
        Ballots::<T>::insert(round_id, &who, Ballot { proposal, votes });

        // 4. Event emission (LAST)
        Self::deposit_event(Event::Voted { round_id, who, proposal, votes });

        Ok(())
    }
}
```

**Rules:**
- `#[pallet::call_index(n)]` REQUIRED on every extrinsic (prevents encoding breakage)
- `#[pallet::weight(...)]` REQUIRED on every extrinsic
- `#[pallet::compact]` for large numeric params (balances, indices)
- Origin check MUST be first line
- Return `DispatchResult` or `DispatchResultWithPostInfo`
- Event emission MUST be last (after all state changes succeed)

---

## Origin Checks

| Check | Returns | Use When |
| :---- | :------ | :------- |
| `ensure_signed(origin)?` | `AccountId` | Any signed account |
| `ensure_root(origin)?` | `()` | Root/sudo only |
| `ensure_none(origin)?` | `()` | Unsigned/inherent |
| `T::EnsurePerson::ensure_origin(origin, &CTX)?` | `Alias` | PoP-verified person |
| `T::AdminOrigin::ensure_origin(origin)?` | `()` | Governance/admin |

- NEVER skip origin check
- Custom origins (EnsurePerson) return domain-specific types (Alias, PersonalId)

---

## Events

```rust
#[pallet::event]
#[pallet::generate_deposit(pub(super) fn deposit_event)]
pub enum Event<T: Config> {
    /// A new round was created.
    RoundCreated { round_id: u32, creator: T::AccountId, end_block: BlockNumberFor<T> },

    /// A vote was cast.
    Voted { round_id: u32, who: T::AccountId, proposal: u8, votes: u32 },

    /// A round was finalized with a winner.
    RoundFinalized { round_id: u32, winner: u8, total_votes: u32 },
}
```

**Rules:**
- Named fields (NOT positional tuples)
- Doc comments on every variant
- `#[pallet::generate_deposit]` auto-creates `deposit_event()` helper
- Events for external consumers ONLY — NEVER read events in runtime logic
- NEVER put unbounded data in events (no `Vec<T>` without bounds)

---

## Errors

```rust
#[pallet::error]
pub enum Error<T> {
    /// The round does not exist.
    RoundNotFound,
    /// The round is not in Open status.
    RoundClosed,
    /// This person has already voted in this round.
    AlreadyVoted,
    /// The proposal index is out of bounds.
    InvalidProposal,
    /// Insufficient balance to cover vote cost.
    InsufficientBalance,
    /// Arithmetic overflow in computation.
    ArithmeticOverflow,
}
```

**Rules:**
- Doc comments on every variant
- Max 4 bytes encoded per error (5 total with DispatchError wrapper)
- Use `ensure!(condition, Error::<T>::ErrorVariant)` pattern
- Use `something.ok_or(Error::<T>::NotFound)?` for Option unwrapping

---

## Panic Prevention

| Pattern | Risk | Safe Alternative |
| :------ | :--- | :--------------- |
| `value.unwrap()` | Panics if None | `value.ok_or(Error::<T>::X)?` |
| `value.expect("msg")` | Panics if None | `value.defensive_ok_or(Error::<T>::X)?` |
| `vec[index]` | Panics if OOB | `vec.get(index).ok_or(Error::<T>::X)?` |
| `a / b` | Panics if b=0 | `a.checked_div(&b).ok_or(Error::<T>::X)?` |

**Defensive traits** (panic in tests, log in production):
- `value.defensive_ok_or(Error::<T>::X)?`
- `defensive_assert!(condition, "reason")`
- Use when condition "MUST" hold but isn't a user error

---

## Hooks

```rust
#[pallet::hooks]
impl<T: Config> Hooks<BlockNumberFor<T>> for Pallet<T> {
    fn on_initialize(n: BlockNumberFor<T>) -> Weight {
        // Mandatory — runs at start of every block
        // MUST be lightweight and bounded
        // MUST return consumed weight
        Weight::zero()
    }

    fn on_finalize(_n: BlockNumberFor<T>) {
        // Runs at end of every block
        // No weight return
    }

    fn on_idle(_n: BlockNumberFor<T>, remaining_weight: Weight) -> Weight {
        // Runs after on_finalize, gets leftover block weight
        // Best for cleanup, garbage collection
        Weight::zero()
    }

    fn offchain_worker(n: BlockNumberFor<T>) {
        // Runs off-chain after block import
        // Can submit unsigned transactions
    }
}
```

**Execution order per block:**
1. `on_runtime_upgrade` (if spec version changed)
2. `on_initialize` (all pallets, in pallet index order) — MANDATORY
3. Extrinsics execution
4. `on_poll` (non-mandatory)
5. `on_idle` (gets remaining weight)
6. `on_finalize` (all pallets)

**Rules for `on_initialize`:**
- MUST be bounded — no unbounded iteration
- MUST return accurate weight
- Panic = block production halts (FATAL for parachains)
- Keep lightweight — heavy work goes in `on_idle` or offchain worker

---

## Helper Methods

```rust
impl<T: Config> Pallet<T> {
    /// Internal helper — NOT a dispatchable.
    fn do_close_round(round_id: u32) -> DispatchResult {
        Rounds::<T>::try_mutate(round_id, |maybe_round| {
            let round = maybe_round.as_mut().ok_or(Error::<T>::RoundNotFound)?;
            ensure!(round.status == RoundStatus::Open, Error::<T>::RoundClosed);
            round.status = RoundStatus::Closed;
            Ok(())
        })
    }

    /// Pot account for holding funds.
    pub fn pot_account_id() -> T::AccountId {
        T::PalletId::get().into_account_truncating()
    }
}
```

- Use `try_mutate` for atomic read-modify-write
- Use `PalletId` for pot/escrow accounts
- Separate business logic into helpers — keeps extrinsics thin

---

## FORBIDDEN

- Missing origin check on any extrinsic
- Missing `#[pallet::call_index]` on any extrinsic
- Panicking in `on_initialize` (halts block production)
- Unbounded iteration in `on_initialize`
- Reading `System::events()` in production code
- Positional tuple fields in events
- Events without doc comments
- `unwrap()` in dispatchable logic
