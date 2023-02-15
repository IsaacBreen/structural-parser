use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::session::Session;
use crate::other::state::{ImmutableState, MutableState};

pub trait Combinator<Subject, ResultValue, MutableState, ImmutableState, Config> {
    fn parse_generator(
        &self,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult<ResultValue>, String>;
}

pub type Id = usize;
