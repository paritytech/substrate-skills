---
quadrant: reference
uid: f6165790  # NO LEETSPEAK
---

# Testing & Benchmarking Patterns

Mock runtime setup, ExtBuilder pattern, test assertions, block progression, benchmarking structure, and weight generation for FRAME pallets.

---

## Mock Runtime (mock.rs)

```rust
use frame_support::{derive_impl, construct_runtime, parameter_types};
use sp_runtime::BuildStorage;

type Block = frame_system::mocking::MockBlock<Test>;

construct_runtime!(
    pub enum Test {
        System: frame_system,
        Balances: pallet_balances,
        MyPallet: my_pallet,
    }
);

#[derive_impl(frame_system::config_preludes::TestDefaultConfig)]
impl frame_system::Config for Test {
    type Block = Block;
}

parameter_types! {
    pub const MaxProposals: u32 = 16;
    pub const MinDuration: u32 = 10;
}

impl my_pallet::Config for Test {
    type RuntimeEvent = RuntimeEvent;
    type WeightInfo = ();  // Zero weights in unit tests
    type MaxProposals = MaxProposals;
    type Currency = Balances;
}
```

**Rules:**
- `type WeightInfo = ()` for unit tests (zero weights)
- Use `#[derive_impl(...)]` for frame_system boilerplate
- Use `parameter_types!` for config constants
- Use `pub static` variants for test-adjustable parameters

---

## Mock EnsurePerson (Individuality SDK)

```rust
pub struct MockEnsurePerson;

impl EnsureOriginWithArg<RuntimeOrigin, Context> for MockEnsurePerson {
    type Success = Alias;

    fn try_origin(o: RuntimeOrigin, _context: &Context) -> Result<Self::Success, RuntimeOrigin> {
        match o.into_signer() {
            Some(id) if id < 5 => {
                let mut alias: Alias = [0u8; 32];
                alias[..8].copy_from_slice(&id.to_le_bytes());
                Ok(alias)
            },
            _ => Err(o),
        }
    }
}

impl CountedMembers for MockEnsurePerson {
    fn active_count() -> u32 { VOTER_COUNT.with(|v| *v.borrow()) }
}

thread_local! {
    static VOTER_COUNT: RefCell<u32> = RefCell::new(10);
}
```

---

## ExtBuilder Pattern

```rust
pub struct ExtBuilder {
    balances: Vec<(u64, u128)>,
}

impl Default for ExtBuilder {
    fn default() -> Self {
        Self { balances: vec![(1, 1000), (2, 1000), (3, 1000)] }
    }
}

impl ExtBuilder {
    pub fn with_balances(mut self, balances: Vec<(u64, u128)>) -> Self {
        self.balances = balances;
        self
    }

    pub fn build(self) -> sp_io::TestExternalities {
        let mut t = frame_system::GenesisConfig::<Test>::default()
            .build_storage()
            .unwrap();

        pallet_balances::GenesisConfig::<Test> {
            balances: self.balances,
        }
        .assimilate_storage(&mut t)
        .unwrap();

        let mut ext = sp_io::TestExternalities::new(t);
        ext.execute_with(|| System::set_block_number(1));
        ext
    }

    pub fn build_and_execute(self, f: impl FnOnce()) {
        self.build().execute_with(f);
    }
}
```

- MUST set block number to 1+ (events NOT recorded at block 0)
- Use builder pattern for flexible test setup
- Chain configuration methods: `.with_balances(...).build_and_execute(|| { ... })`

---

## Block Progression

```rust
pub fn next_block() {
    let now = System::block_number();
    <AllPalletsWithSystem as frame_support::traits::OnFinalize<u64>>::on_finalize(now);
    System::set_block_number(now + 1);
    <AllPalletsWithSystem as frame_support::traits::OnInitialize<u64>>::on_initialize(now + 1);
}

pub fn run_to_block(n: u64) {
    while System::block_number() < n {
        next_block();
    }
}
```

- MUST call `on_finalize` then `on_initialize` when testing hooks
- Use `run_to_block(n)` for time-dependent tests (cooldowns, expiry)

---

## Test Assertions

| Macro | Purpose | Use When |
| :---- | :------ | :------- |
| `assert_ok!(call)` | Call succeeds | Happy path |
| `assert_noop!(call, Error::X)` | Call fails AND storage unchanged | Error path (preferred) |
| `assert_err!(call, Error::X)` | Call fails with specific error | Error path (storage may change) |
| `assert_storage_noop!(call)` | Storage unchanged regardless of result | Invariant checks |
| `System::assert_has_event(event.into())` | Event was emitted | Event verification |
| `System::assert_last_event(event.into())` | Last event matches | Event ordering |

```rust
#[test]
fn vote_fails_if_round_closed() {
    ExtBuilder::default().build_and_execute(|| {
        assert_ok!(MyPallet::create_round(RuntimeOrigin::signed(1), ...));
        run_to_block(100); // Round expires

        assert_noop!(
            MyPallet::vote(RuntimeOrigin::signed(2), 0, 1, 5),
            Error::<Test>::RoundClosed
        );
    });
}
```

---

## Test Organization

```rust
#[cfg(test)]
mod tests;

// In tests.rs or tests/mod.rs:
mod mock;
use mock::*;

mod creation_tests {
    use super::*;

    #[test]
    fn create_round_works() { ... }

    #[test]
    fn create_round_fails_without_person() { ... }
}

mod voting_tests {
    use super::*;

    #[test]
    fn vote_works() { ... }

    #[test]
    fn vote_locks_tokens() { ... }

    #[test]
    fn double_vote_rejected() { ... }
}
```

---

## Benchmarking (benchmarking.rs)

```rust
#![cfg(feature = "runtime-benchmarks")]

use super::*;
use frame_benchmarking::v2::*;
use frame_system::RawOrigin;

#[benchmarks]
mod benchmarks {
    use super::*;

    #[benchmark]
    fn create_round() {
        // Setup: worst-case scenario
        let caller: T::AccountId = whitelisted_caller();

        #[extrinsic_call]
        _(RawOrigin::Signed(caller), /* params */);

        // Post-condition verification
        assert!(Rounds::<T>::contains_key(0));
    }

    #[benchmark]
    fn vote() {
        // Setup worst case: maximum storage reads/writes
        let caller: T::AccountId = whitelisted_caller();
        // ... create round, register proposals, fund caller ...

        #[extrinsic_call]
        _(RawOrigin::Signed(caller), round_id, proposal, votes);

        // Verify
        assert!(Ballots::<T>::contains_key(round_id, alias));
    }
}
```

**Rules:**
- Feature-gated: `#![cfg(feature = "runtime-benchmarks")]`
- MUST test worst-case scenarios (most reads/writes)
- Use `whitelisted_caller()` (avoids accounting overhead)
- Use `#[extrinsic_call]` macro for the measured call
- Post-execution assertions REQUIRED

---

## Weights (weights.rs)

```rust
pub trait WeightInfo {
    fn create_round() -> Weight;
    fn vote() -> Weight;
    fn finalize() -> Weight;
    fn reclaim() -> Weight;
}

/// Unit test implementation (zero weights)
impl WeightInfo for () {
    fn create_round() -> Weight { Weight::zero() }
    fn vote() -> Weight { Weight::zero() }
    fn finalize() -> Weight { Weight::zero() }
    fn reclaim() -> Weight { Weight::zero() }
}
```

- Auto-generated by benchmark runner into `SubstrateWeight<T>` impl
- `()` impl provides zero weights for unit tests
- Weight = `Weight::from_parts(ref_time, proof_size)` + DB reads/writes

---

## FORBIDDEN

- Tests at block 0 expecting events (events NOT recorded at genesis)
- Reading `System::events()` in production code (inflates PoV)
- `assert_err!` when `assert_noop!` is appropriate (noop checks storage unchanged)
- Benchmarking happy path only (MUST benchmark worst case)
- Missing `()` WeightInfo implementation
- Benchmarks without post-condition assertions
