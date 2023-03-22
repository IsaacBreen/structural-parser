use crate::base_traits::{Combinator, DefaultId};
use crate::combinator::backtrack::{
    persist_until_all_satisfied, recurse_with_initial_value, recurse_without_initial_value,
};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::{Arg, PostponedInit};
use crate::other::session::Session;
use crate::other::state::{CarriedState, ImmutableState, MutableState};
use pyo3::prelude::*;

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Choice {
    pub args: Vec<DefaultId>,
}

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Sequence {
    pub args: Vec<DefaultId>,
}

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Repeat {
    pub arg: DefaultId,
}

#[pymethods]
impl Choice {
    #[new]
    pub fn new(args: Vec<DefaultId>) -> Self {
        Choice { args }
    }
}

#[pymethods]
impl Sequence {
    #[new]
    pub fn new(args: Vec<DefaultId>) -> Self {
        Sequence { args }
    }
}

#[pymethods]
impl Repeat {
    #[new]
    pub fn new(arg: DefaultId) -> Self {
        Repeat { arg }
    }
}
