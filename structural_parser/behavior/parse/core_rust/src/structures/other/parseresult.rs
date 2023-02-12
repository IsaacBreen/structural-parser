use pyo3::prelude::*;

use crate::other::controlflowmanager::ControlFlowManagerImmutableState;
use crate::other::postponed_init::PostponedInit;
use crate::other::state::CarriedState;

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct ParseResult {
    #[pyo3(get)]
    pub(crate) value: PostponedInit,
    #[pyo3(get)]
    pub(crate) carried: CarriedState,
}

#[pymethods]
impl ParseResult {
    #[new]
    pub fn new(value: PostponedInit) -> Self {
        ParseResult {
            carried: CarriedState::new(),
            value,
        }
    }
}

impl ParseResult {
    pub fn dummy() -> Self {
        ParseResult {
            value: PostponedInit {
                id: 0,
                items: vec![],
            },
            carried: CarriedState::new(),
        }
    }
}
