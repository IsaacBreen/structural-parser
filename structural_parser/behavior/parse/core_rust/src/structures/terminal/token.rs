use crate::base_traits::{Combinator, DefaultId};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::{Arg, PostponedInit};
use crate::other::session::Session;
use crate::other::state::{MutableState, TerminalResultMaker};
use crate::ImmutableState;

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Token {
    pub value: usize,
}

impl Token {
    pub fn new(value: usize) -> Self {
        Token { value }
    }
}

impl<Subject, MutableState, ImmutableState, Config> Combinator<Subject, MutableState, ImmutableState, Config, Token> for Token where ImmutableState: TerminalResultMaker<Token> {
    fn parse_generator(
        &self,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult<Token>, String> {
        immutable_state.make_result(self.clone(), 0)
    }
}
