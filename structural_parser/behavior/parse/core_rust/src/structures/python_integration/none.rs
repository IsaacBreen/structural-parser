use crate::base_traits::{Combinator, DefaultId};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::PostponedInit;
use crate::other::session::Session;
use crate::other::state::{LeftRecursionHandler, MutableState, TerminalResultMaker};
use crate::ImmutableState;
use pyo3::prelude::*;

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct NoneProxy {}

#[pymethods]
impl NoneProxy {
    #[new]
    pub fn new() -> Self {
        NoneProxy {}
    }
}
