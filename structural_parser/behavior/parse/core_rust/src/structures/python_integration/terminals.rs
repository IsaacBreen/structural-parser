use crate::base_traits::{Combinator, DefaultId};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::{Arg, PostponedInit};
use crate::other::session::Session;
use crate::other::state::{ImmutableState, MutableState};
use fancy_regex;
use pyo3::prelude::*;

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Literal {
    pub(crate) value: String,
}

#[pyclass]
#[derive(Clone, Debug)]
pub struct Regex {
    pub(crate) regex: fancy_regex::Regex,
}


#[pymethods]
impl Literal {
    #[new]
    pub fn new(value: String) -> Self {
        Literal { value }
    }
}

#[pymethods]
impl Regex {
    #[new]
    pub fn new(value: String) -> Self {
        // Add the caret to the regex to make sure it matches from the beginning of the string
        Regex {
            regex: fancy_regex::Regex::new(&format!("^({})", value)).unwrap(),
        }
    }
}
