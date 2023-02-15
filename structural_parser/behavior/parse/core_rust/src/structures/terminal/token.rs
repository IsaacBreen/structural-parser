use crate::base_traits::{Combinator, Id};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::{Arg, PostponedInit};
use crate::other::session::Session;
use crate::other::state::MutableState;
use crate::ImmutableState;
use pyo3::prelude::*;
use pyo3::types::PyTuple;

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Token {
    pub value: usize
}

#[pymethods]
impl Token {
    #[new]
    pub fn new(value: usize) -> Self {
        Token { value }
    }
}

impl Combinator<Vec<Token>> for Token {
    fn parse_generator(
        &self,
        id: Id,
        _mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config<Vec<Token>>,
        session: &mut Session,
    ) -> Result<ParseResult, String> {
        // Left-injectors prohibit terminals from matching
        if immutable_state.left_inject.is_some() {
            return Err("Left-injector".to_string());
        }
        if config.subject[immutable_state.carried.string_match_state.index] == *self {
            session.register_hit("Token match");
            // Return the result
            let mut carried = immutable_state.carried.clone();
            carried.string_match_state.index += 1;
            Ok(ParseResult { value: PostponedInit { id, items: vec![Arg::Token(self.clone())] }, carried })
        } else {
            Err("Token mismatch".to_string())
        }
    }
}

impl ToPyObject for Token {
    fn to_object(&self, py: Python) -> PyObject {
        let args = PyTuple::new(py, &[self.value.to_object(py)]);
        let py_class = py.get_type::<PostponedInit>();
        py_class.call(args, None).unwrap().to_object(py)
    }
}
