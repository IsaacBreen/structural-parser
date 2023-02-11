use std::cmp::min;
use crate::base_traits::{Combinator, Id};
use crate::other::config::Config;
use crate::other::postponed_init::{Arg, PostponedInit};
use crate::other::parseresult::ParseResult;
use crate::other::session::Session;
use crate::State;

use pyo3::prelude::*;

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Literal {
    pub(crate) value: String,
}

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Regex {
    value: String,
}

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct NoneProxy {}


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
        Regex { value }
    }
}

#[pymethods]
impl NoneProxy {
    #[new]
    pub fn new() -> Self {
        NoneProxy {}
    }
}


impl Combinator for Literal {
    fn parse_generator(
        &self,
        id: Id,
        state: &State,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult, String> {
        // Left-injectors prohibit terminals from matching
        if state.left_inject.is_some() {
            return Err("Left-injector".to_string());
        }
        let value = &config.string[state.carried.string_match_state.index..min(state.carried.string_match_state.index + 100, config.string.len())];
        if value.starts_with(&self.value) {
            // Return the result
            let mut carried = state.carried.clone();
            carried.string_match_state.index += self.value.len();
            return Ok(ParseResult {
                value: PostponedInit { id, items: vec![Arg::String(self.value.clone())] },
                carried
            })
        }
        Err("Mismatch".to_string())
    }
}


impl Combinator for Regex {
    fn parse_generator(
        &self,
        id: Id,
        state: &State,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult, String> {
        // Left-injectors prohibit terminals from matching
        if state.left_inject.is_some() {
            return Err("Left-injector".to_string());
        }
        let value = &config.string[state.carried.string_match_state.index..min(state.carried.string_match_state.index + 100, config.string.len())];
        // Add the caret to the regex to make sure it matches from the beginning of the string
        let regex = regex::Regex::new(&format!("^({})", self.value)).unwrap();
        if let Some(captures) = regex.captures(value) {
            // Return the result
            let mut carried = state.carried.clone();
            carried.string_match_state.index += captures.get(0).unwrap().as_str().len();
            return Ok(ParseResult {
                value: PostponedInit { id, items: vec![Arg::String(captures.get(0).unwrap().as_str().to_string())] },
                carried
            })
        }
        Err("Mismatch".to_string())
    }
}


impl Combinator for NoneProxy {
    fn parse_generator(
        &self,
        id: Id,
        state: &State,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult, String> {
        // Left-injectors prohibit terminals from matching
        if state.left_inject.is_some() {
            return Err("Left-injector".to_string());
        }
        Ok(ParseResult {
            value: PostponedInit { id, items: vec![] },
            carried: state.carried.clone()
        })
    }
}


#[cfg(test)]
mod tests {
    use crate::base_traits::{Combinator, Id};
    use crate::other::config::Config;
    use crate::other::postponed_init::{Arg, PostponedInit};
    use crate::other::parseresult::ParseResult;
    use crate::other::session::Session;
    use crate::State;

    use super::*;

    #[test]
    fn test_literal_abc() {
        let literal = Literal { value: "abc".to_string() };
        let id = 0;
        let value = "abc".to_string();
        let state = State::new();
        let config = Config::new(value);
        let mut session = Session::new();
        let result = literal.parse_generator(id, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id, items: vec![Arg::String("abc".to_string())] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "");
    }

    #[test]
    fn test_regex_abc() {
        let regex = Regex { value: "abc".to_string() };
        let id = 0;
        let value = "abc".to_string();
        let state = State::new();
        let config = Config::new(value);
        let mut session = Session::new();
        let result = regex.parse_generator(id, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id, items: vec![Arg::String("abc".to_string())] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "");
    }

    #[test]
    fn test_regex_choice() {
        let regex = Regex { value: "abc|def".to_string() };
        let id = 0;
        let value = "abc".to_string();
        let state = State::new();
        let config = Config::new(value);
        let mut session = Session::new();
        let result = regex.parse_generator(id, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id, items: vec![Arg::String("abc".to_string())] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "");
    }

    #[test]
    fn test_regex_float() {
        let regex = Regex { value: r"\d*\.\d+".to_string() };
        let id = 0;
        let value = "3.14".to_string();
        let state = State::new();
        let config = Config::new(value);
        let mut session = Session::new();
        let result = regex.parse_generator(id, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id, items: vec![Arg::String("3.14".to_string())] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "");
    }

    #[test]
    fn test_regex_quoted_string() {
        let regex = Regex { value: r#""[^"]*""#.to_string() };
        let id = 0;
        let value = r#""Hello, world!""#.to_string();
        let state = State::new();
        let config = Config::new(value);
        let mut session = Session::new();
        let result = regex.parse_generator(id, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id, items: vec![Arg::String(r#""Hello, world!""#.to_string())] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "");
    }

    #[test]
    fn test_regex_symbol() {
        let regex = Regex { value: r"[a-zA-Z_][a-zA-Z0-9_]*".to_string() };
        let id = 0;
        let value = "hello_world".to_string();
        let state = State::new();
        let config = Config::new(value);
        let mut session = Session::new();
        let result = regex.parse_generator(id, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id, items: vec![Arg::String("hello_world".to_string())] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "");
    }
}