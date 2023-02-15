use crate::base_traits::{Combinator, Id};
use crate::combinator::backtrack::{
    persist_until_all_satisfied, recurse_with_initial_value, recurse_without_initial_value,
};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::{Arg, PostponedInit};
use crate::other::session::Session;
use crate::other::state::{CarriedState, ImmutableState, MutableState, ParseArgs};
use pyo3::prelude::*;

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Choice {
    pub args: Vec<Id>,
}

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Sequence {
    pub args: Vec<Id>,
}

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Repeat {
    pub arg: Id,
}

#[pymethods]
impl Choice {
    #[new]
    pub fn new(args: Vec<Id>) -> Self {
        Choice { args }
    }
}

#[pymethods]
impl Sequence {
    #[new]
    pub fn new(args: Vec<Id>) -> Self {
        Sequence { args }
    }
}

#[pymethods]
impl Repeat {
    #[new]
    pub fn new(arg: Id) -> Self {
        Repeat { arg }
    }
}
