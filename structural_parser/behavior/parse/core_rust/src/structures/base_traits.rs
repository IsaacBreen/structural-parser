use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::session::Session;
use crate::other::state::{ImmutableState, MutableState};

pub trait Combinator<Subject> {
    fn parse_generator(
        &self,
        id: Id,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config<Subject>,
        session: &mut Session,
    ) -> Result<ParseResult, String>;
}

pub type Id = usize;
