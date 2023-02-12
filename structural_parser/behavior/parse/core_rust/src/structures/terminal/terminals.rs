use std::cmp::min;

use fancy_regex;
use pyo3::prelude::*;

use crate::base_traits::{Combinator, Id};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::{Arg, PostponedInit};
use crate::other::session::Session;
use crate::other::state::{ImmutableState, MutableState};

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
        // Add the caret to the regex to make sure it matches from the beginning of the string
        Regex {
            regex: fancy_regex::Regex::new(&format!("^({})", value)).unwrap(),
        }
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
        _mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult, String> {
        // Left-injectors prohibit terminals from matching
        if immutable_state.left_inject.is_some() {
            return Err("Left-injector".to_string());
        }
        let value = &config.string[immutable_state.carried.string_match_state.index
            ..min(
                immutable_state.carried.string_match_state.index + 1000,
                config.string.len(),
            )];
        if value.starts_with(&self.value) {
            session.register_hit("Literal match");
            // Return the result
            let mut carried = immutable_state.carried.clone();
            carried.string_match_state.index += self.value.len();
            return Ok(ParseResult {
                value: PostponedInit {
                    id,
                    items: vec![Arg::String(self.value.clone())],
                },
                carried,
            });
        }
        session.register_hit("Literal mismatch");
        Err("Mismatch".to_string())
    }
}

impl Combinator for Regex {
    fn parse_generator(
        &self,
        id: Id,
        _mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult, String> {
        // Left-injectors prohibit terminals from matching
        if immutable_state.left_inject.is_some() {
            return Err("Left-injector".to_string());
        }
        let value = &config.string[immutable_state.carried.string_match_state.index
            ..min(
                immutable_state.carried.string_match_state.index + 1000,
                config.string.len(),
            )];
        let result = self.regex.find(value).unwrap();
        if let Some(matches) = result {
            session.register_hit("Regex match");
            // Return the result
            let mut carried = immutable_state.carried.clone();
            carried.string_match_state.index += matches.end();
            return Ok(ParseResult {
                value: PostponedInit {
                    id,
                    items: vec![Arg::String(matches.as_str().to_string())],
                },
                carried,
            });
        }
        session.register_hit("Regex mismatch");
        Err("Mismatch".to_string())
    }
}

impl Combinator for NoneProxy {
    fn parse_generator(
        &self,
        id: Id,
        _mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        _config: &Config,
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

#[cfg(test)]
mod tests {
    use crate::base_traits::Combinator;
    use crate::other::config::Config;

    use crate::other::postponed_init::{Arg, PostponedInit};
    use crate::other::session::Session;

    use super::*;

    #[test]
    fn test_literal_abc() {
        let literal = Literal {
            value: "abc".to_string(),
        };
        let id = 0;
        let value = "abc".to_string();
        let mut mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();
        let config = Config::new(value);
        let mut session = Session::default();
        let result = literal
            .parse_generator(
                id,
                &mut mutable_state,
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id,
                items: vec![Arg::String("abc".to_string())],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            ""
        );
    }

    #[test]
    fn test_regex_abc() {
        let regex = Regex::new("abc".to_string());
        let id = 0;
        let value = "abc".to_string();
        let mut mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();
        let config = Config::new(value);
        let mut session = Session::default();
        let result = regex
            .parse_generator(
                id,
                &mut mutable_state,
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id,
                items: vec![Arg::String("abc".to_string())],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            ""
        );
    }

    #[test]
    fn test_regex_choice() {
        let regex = Regex::new("abc|def".to_string());
        let id = 0;
        let value = "abc".to_string();
        let mut mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();
        let config = Config::new(value);
        let mut session = Session::default();
        let result = regex
            .parse_generator(
                id,
                &mut mutable_state,
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id,
                items: vec![Arg::String("abc".to_string())],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            ""
        );
    }

    #[test]
    fn test_regex_float() {
        let regex = Regex::new(r"\d*\.\d+".to_string());
        let id = 0;
        let value = "3.14".to_string();
        let mut mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();
        let config = Config::new(value);
        let mut session = Session::default();
        let result = regex
            .parse_generator(
                id,
                &mut mutable_state,
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id,
                items: vec![Arg::String("3.14".to_string())],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            ""
        );
    }

    #[test]
    fn test_regex_quoted_string() {
        let regex = Regex::new(r#""[^"]*""#.to_string());
        let id = 0;
        let value = r#""Hello, world!""#.to_string();
        let mut mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();
        let config = Config::new(value);
        let mut session = Session::default();
        let result = regex
            .parse_generator(
                id,
                &mut mutable_state,
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id,
                items: vec![Arg::String(r#""Hello, world!""#.to_string())],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            ""
        );
    }

    #[test]
    fn test_regex_symbol() {
        let regex = Regex::new(r"[a-zA-Z_][a-zA-Z0-9_]*".to_string());
        let id = 0;
        let value = "hello_world".to_string();
        let mut mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();
        let config = Config::new(value);
        let mut session = Session::default();
        let result = regex
            .parse_generator(
                id,
                &mut mutable_state,
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id,
                items: vec![Arg::String("hello_world".to_string())],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            ""
        );
    }
}
