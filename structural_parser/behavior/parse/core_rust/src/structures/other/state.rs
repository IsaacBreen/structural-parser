use crate::base_traits::{Combinator, Id};
use crate::other::controlflowmanager::ControlFlowManager;
use crate::other::parseresult::ParseResult;

use pyo3::prelude::*;

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct ParseArgs {
    pub(crate) value: StringMatchState,
    pub(crate) to: Id,
}

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct StringMatchState {
    #[pyo3(get)]
    pub(crate) index: usize,
}

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct CarriedState {
    #[pyo3(get)]
    pub(crate) flow: ControlFlowManager,
    #[pyo3(get)]
    pub(crate) string_match_state: StringMatchState,
}

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct State {
    pub carried: CarriedState,
    pub(crate) skip: Vec<ParseArgs>,
    pub(crate) left_inject: Option<(ParseArgs, ParseResult)>,
}

impl StringMatchState {
    pub(crate) fn new() -> Self {
        StringMatchState { index: 0 }
    }

    pub fn get_leftover(&self, value: &str) -> String {
        value[self.index..].to_string()
    }
}

impl CarriedState {
    pub(crate) fn new() -> Self {
        CarriedState {
            flow: ControlFlowManager::new(),
            string_match_state: StringMatchState::new(),
        }
    }
}

impl State {
    pub(crate) fn new() -> Self {
        State {
            carried: CarriedState::new(),
            skip: Vec::new(),
            left_inject: Option::None,
        }
    }
}

