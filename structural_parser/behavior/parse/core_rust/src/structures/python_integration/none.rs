use crate::base_traits::{Combinator, Id};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::PostponedInit;
use crate::other::session::Session;
use crate::other::state::MutableState;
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


impl<Subject> Combinator<Subject> for NoneProxy {
    fn parse_generator(
        &self,
        id: Id,
        _mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        _config: &Config<Subject>,
        _session: &mut Session,
    ) -> Result<ParseResult, String> {
        // Left-injectors prohibit terminals from matching
        if immutable_state.left_inject.is_some() {
            return Err("Left-injector".to_string());
        }
        Ok(ParseResult {
            value: PostponedInit { id, items: vec![] },
            carried: immutable_state.carried.clone(),
        })
    }
}
