use crate::other::controlflowmanager::ControlFlowManager;
use crate::other::postponed_init::PostponedInit;

use pyo3::prelude::*;

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct ParseResult {
    #[pyo3(get)]
    pub(crate) value: PostponedInit,
    #[pyo3(get)]
    pub(crate) flow: ControlFlowManager,
    #[pyo3(get)]
    pub(crate) leftover: String,
}

#[pymethods]
impl ParseResult {
    #[new]
    pub fn new(value: PostponedInit, flow: ControlFlowManager, leftover: String) -> Self {
        ParseResult { value, flow, leftover }
    }
}

impl ParseResult {
    pub fn dummy() -> Self {
        ParseResult {
            value: PostponedInit { id: 0, items: vec![] },
            flow: ControlFlowManager::new(),
            leftover: String::new(),
        }
    }
}