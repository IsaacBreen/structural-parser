use std::fmt::Debug;
use crate::base_traits::{Combinator, DefaultId};
use crate::other::controlflowmanager::{ControlFlowManagerImmutableState, ControlFlowManagerMutableState, HasControlFlowManagerImmutableState, HasControlFlowManagerMutableState};
use crate::other::parseresult::ParseResult;
use pyo3::prelude::*;

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct StringMatchState {
    pub(crate) index: usize,
}

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct CarriedState {
    pub(crate) flow: ControlFlowManagerImmutableState,
    pub(crate) string_match_state: StringMatchState,
}

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Injection<ResultValue> {
    pub(crate) value: ResultValue,
    pub(crate) string_match_state: StringMatchState,
}

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct ImmutableState<ResultValue, Node> {
    pub carried: CarriedState,
    pub(crate) skip: Vec<(Node, StringMatchState)>,
    pub(crate) left_inject: Option<((Node, StringMatchState), Injection<ResultValue>)>,
}

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct MutableState {
    pub(crate) flow: ControlFlowManagerMutableState,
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
            flow: ControlFlowManagerImmutableState::new(),
            string_match_state: StringMatchState::new(),
        }
    }
}

impl<Node, ResultValue> ImmutableState<ResultValue, Node> {
    pub(crate) fn new() -> Self {
        ImmutableState {
            carried: CarriedState::new(),
            skip: Vec::new(),
            left_inject: None,
        }
    }
}

impl MutableState {
    pub(crate) fn new() -> Self {
        MutableState { flow: ControlFlowManagerMutableState::new() }
    }
}

pub trait LeftRecursionHandler<ResultValue, Node> {
    fn should_skip_nonterminal(&self, arg: &Node) -> bool;
    fn inject(&self, arg: &Node) -> Option<ParseResult<ResultValue>>;
}

impl<ResultValue, Node> LeftRecursionHandler<ResultValue, Node> for ImmutableState<ResultValue, Node> where Node: Clone + PartialEq, ResultValue: Clone {
    fn should_skip_nonterminal(&self, node: &Node) -> bool {
        self.skip.iter().any(|(arg_to_skip, string_match_state_to_skip)| {
            arg_to_skip == node && string_match_state_to_skip == &self.carried.string_match_state
        })
    }

    fn inject(&self, node: &Node) -> Option<ParseResult<ResultValue>> {
        // TODO: this function should inject a reference to the value rather than a clone. The value
        // should be immutable, so cloning is an unnecessary expense.
        self.left_inject.as_ref().and_then(|((arg_to_inject, string_match_state_to_inject), injection)| {
            if arg_to_inject == node && string_match_state_to_inject == &self.carried.string_match_state {
                Some(ParseResult {
                    value: injection.value.clone(),
                    carried: CarriedState {
                        flow: self.carried.flow.clone(),
                        string_match_state: injection.string_match_state.clone(),
                    },
                })
            } else {
                None
            }
        })
    }
}

pub trait TerminalResultMaker<ResultValue> {
    fn make_result(&self, value: ResultValue, consumed: usize) -> Result<ParseResult<ResultValue>, String>;
}

impl<ResultValue, Node> TerminalResultMaker<ResultValue> for ImmutableState<ResultValue, Node> where Node: Clone + PartialEq, ResultValue: Clone {
    fn make_result(&self, value: ResultValue, consumed: usize) -> Result<ParseResult<ResultValue>, String> {
        // If there is a left injection, fail.
        if self.left_inject.is_some() {
            return Err("Cannot make a result when there is a value to inject.".to_string());
        }
        let new_string_match_state = StringMatchState {
            index: self.carried.string_match_state.index + consumed,
        };
        Ok(ParseResult {
            value,
            carried: CarriedState {
                flow: self.carried.flow.clone(),
                string_match_state: new_string_match_state,
            },
        })
    }
}

pub trait HasStringMatchState {
    fn get_string_match_state(&self) -> &StringMatchState;
}

impl<ResultValue, Node> HasStringMatchState for ImmutableState<ResultValue, Node> {
    fn get_string_match_state(&self) -> &StringMatchState {
        &self.carried.string_match_state
    }
}

pub trait HasGetCarriedState {
    fn get_carried_state(&self) -> &CarriedState;
}

impl<Node, ResultValue> HasGetCarriedState for ImmutableState<ResultValue, Node> {
    fn get_carried_state(&self) -> &CarriedState {
        &self.carried
    }
}

pub trait HasGetCarriedStateMut {
    fn get_carried_state_mut(&mut self) -> &mut CarriedState;
}

impl<Node, ResultValue> HasGetCarriedStateMut for ImmutableState<ResultValue, Node> {
    fn get_carried_state_mut(&mut self) -> &mut CarriedState {
        &mut self.carried
    }
}

// TODO: this is horrific.
pub trait HasGetLeftInject<Node, ResultValue> {
    fn get_left_inject(&self) -> &Option<((Node, StringMatchState), Injection<ResultValue>)>;
}

impl<Node, ResultValue> HasGetLeftInject<Node, ResultValue> for ImmutableState<ResultValue, Node> {
    fn get_left_inject(&self) -> &Option<((Node, StringMatchState), Injection<ResultValue>)> {
        &self.left_inject
    }
}

pub trait HasGetSkip<Node> {
    fn get_skip(&self) -> &Vec<(Node, StringMatchState)>;
}

impl<Node, ResultValue> HasGetSkip<Node> for ImmutableState<ResultValue, Node> {
    fn get_skip(&self) -> &Vec<(Node, StringMatchState)> {
        &self.skip
    }
}

pub trait AdvanceState<R> {
    fn advance(&mut self, result: &ParseResult<R>);
}

impl<Node, ResultValue> AdvanceState<ResultValue> for ImmutableState<ResultValue, Node> {
    fn advance(&mut self, result: &ParseResult<ResultValue>) {
        if self.get_string_match_state() != &result.carried.string_match_state {
            // The input has advanced, so we relax the left-recursion avoidance stuff.
            self.skip = vec![];
            self.left_inject = None;
        }
        self.carried = result.carried.clone();
    }
}

impl HasControlFlowManagerMutableState for MutableState {
    fn get_control_flow_manager_mutable_state(&self) -> ControlFlowManagerMutableState {
        self.flow.clone()
    }

    fn get_control_flow_manager_mutable_state_ref(&self) -> &ControlFlowManagerMutableState {
        &self.flow
    }

    fn get_control_flow_manager_mutable_state_mut(&mut self) -> &mut ControlFlowManagerMutableState {
        &mut self.flow
    }
}

impl<ResultValue, Node> HasControlFlowManagerImmutableState for ImmutableState<ResultValue, Node> {
    fn get_control_flow_manager_immutable_state(&self) -> ControlFlowManagerImmutableState {
        self.carried.flow.clone()
    }

    fn get_control_flow_manager_immutable_state_ref(&self) -> &ControlFlowManagerImmutableState {
        &self.carried.flow
    }

    fn get_control_flow_manager_immutable_state_mut(&mut self) -> &mut ControlFlowManagerImmutableState {
        &mut self.carried.flow
    }
}