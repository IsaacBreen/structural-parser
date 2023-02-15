use crate::other::postponed_init::PostponedInit;
use crate::other::state::CarriedState;
use pyo3::prelude::*;

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct ParseResult<T> {
    pub(crate) value: T,
    pub(crate) carried: CarriedState,
}

impl<T> ParseResult<T> {
    pub fn new(value: T) -> Self {
        ParseResult { carried: CarriedState::new(), value }
    }
}
