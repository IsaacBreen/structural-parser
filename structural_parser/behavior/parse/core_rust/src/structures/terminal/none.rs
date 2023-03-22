use crate::base_traits::{Combinator, DefaultId};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::PostponedInit;
use crate::other::session::Session;
use crate::other::state::{MutableState, TerminalResultMaker};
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


impl<Subject, MutableState, ImmutableState, Config> Combinator<Subject, MutableState, ImmutableState, Config, Option<()>> for NoneProxy where ImmutableState: TerminalResultMaker<Option<()>> {
    fn parse_generator(
        &self,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult<Option<()>>, String> {
        immutable_state.make_result(None, 0)
    }
}
