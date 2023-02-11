use crate::base_traits::{Combinator, Id};
use crate::other::controlflowmanager::ControlFlowManager;
use crate::other::result::ParseResult;


#[derive(PartialEq, Eq, Clone, Debug)]
pub struct ParseArgs {
    pub(crate) value: String,
    pub(crate) to: Id,
}

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct State {
    pub(crate) flow: ControlFlowManager,
    pub(crate) skip: Vec<ParseArgs>,
    pub(crate) left_inject: Option<(ParseArgs, ParseResult)>,
}

impl State {
    pub(crate) fn new() -> Self {
        State {
            flow: ControlFlowManager::new(),
            skip: Vec::new(),
            left_inject: Option::None,
        }
    }
}

