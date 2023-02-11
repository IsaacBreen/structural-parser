use pyo3::prelude::*;

use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::session::Session;
use crate::State;

pub trait Combinator {
    fn parse_generator(
        &self,
        id: Id,
        state: &State,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult, String>;
}

pub type Id = u64;
