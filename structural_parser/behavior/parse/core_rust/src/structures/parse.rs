use std::collections::HashMap;
use std::iter::Map;

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::PyDict;

use crate::base_traits::{Combinator, Id};
use crate::combinator::combinators::{Choice, Repeat, Sequence};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::session::Session;
use crate::other::state::{ImmutableState, MutableState};
use crate::terminal::terminals::{Literal, NoneProxy, Regex};

#[pyfunction]
pub(crate) fn parse(start_id: Id, string: &str, symbol_table: &PyDict) -> ParseResult {
    let mut mutable_state = MutableState::new(); let immutable_state = ImmutableState::new();
    let mut config = Config::new(string.to_string());
    let mut session = Session::new();

    // Update the symbol table
    for (key, value) in symbol_table.iter() {
        let key = key.extract::<Id>().unwrap();
        // Value is one of Sequence, Repeat, Choice, Literal, Regex, or NoneProxy
        if let Ok(sequence) = value.extract::<Sequence>() {
            config.symbol_table.insert(key, Box::new(sequence));
        } else if let Ok(repeat) = value.extract::<Repeat>() {
            config.symbol_table.insert(key, Box::new(repeat));
        } else if let Ok(choice) = value.extract::<Choice>() {
            config.symbol_table.insert(key, Box::new(choice));
        } else if let Ok(literal) = value.extract::<Literal>() {
            config.symbol_table.insert(key, Box::new(literal));
        } else if let Ok(regex) = value.extract::<Regex>() {
            config.symbol_table.insert(key, Box::new(regex));
        } else if let Ok(none_proxy) = value.extract::<NoneProxy>() {
            config.symbol_table.insert(key, Box::new(none_proxy));
        } else {
            panic!("Invalid symbol table entry");
        }
    }

    // Parse
    let result =
        config.symbol_table[&start_id].parse_generator(start_id, &mut mutable_state,&immutable_state, &config, &mut session);

    session.pretty_print();

    match result {
        Ok(result) => result,
        Err(error) => panic!("Error: {:?}", error),
    }
}
