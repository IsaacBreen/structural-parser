use crate::base_traits::{Combinator, Id};
use crate::other::config::Config;
use crate::other::postponed_init::{Arg, PostponedInit};
use crate::other::result::ParseResult;
use crate::other::session::Session;
use crate::State;
use fancy_regex;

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
        value: &String,
        state: &State,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult, String> {
        // Left-injectors prohibit terminals from matching
        if state.left_inject.is_some() {
            return Err("Left-injector".to_string());
        }
        if value.starts_with(&self.value) {
            // Return the result
            return Ok(ParseResult {
                value: PostponedInit { id, items: vec![Arg::String(self.value.clone())] },
                flow: state.flow.clone(),
                leftover: value[self.value.len()..].to_string(),
            })
        }
        Err("Mismatch".to_string())
    }
}


impl Combinator for Regex {
    fn parse_generator(
        &self,
        id: Id,
        value: &String,
        state: &State,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult, String> {
        // Left-injectors prohibit terminals from matching
        if state.left_inject.is_some() {
            return Err("Left-injector".to_string());
        }
        // Add the caret to the regex to make sure it matches from the beginning of the string
        let regex = fancy_regex::Regex::new(&format!("^({})", self.value)).unwrap();
        // Check that the regex is ok and it contains a value (unwraps)
        let captures = regex.captures(value).unwrap();
        if captures.is_some() {
            // Return the result
            return Ok(ParseResult {
                value: PostponedInit { id, items: vec![Arg::String(captures.as_ref().unwrap()[0].to_string())] },
                flow: state.flow.clone(),
                leftover: value[captures.as_ref().unwrap()[0].len()..].to_string(),
            })
        }
        Err("Mismatch".to_string())
    }
}


impl Combinator for NoneProxy {
    fn parse_generator(
        &self,
        id: Id,
        value: &String,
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
            flow: state.flow.clone(),
            leftover: value.clone(),
        })
    }
}


#[cfg(test)]
mod tests {
    use crate::base_traits::{Combinator, Id};
    use crate::other::config::Config;
    use crate::other::postponed_init::{Arg, PostponedInit};
    use crate::other::result::ParseResult;
    use crate::other::session::Session;
    use crate::State;

    use super::*;

    #[test]
    fn test_literal_abc() {
        let literal = Literal { value: "abc".to_string() };
        let id = 0;
        let value = "abc".to_string();
        let state = State::new();
        let config = Config::new();
        let mut session = Session::new();
        let result = literal.parse_generator(id, &value,&state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id, items: vec![Arg::String("abc".to_string())] });
        assert_eq!(result.leftover, "");
    }

    #[test]
    fn test_regex_abc() {
        let regex = Regex { value: "abc".to_string() };
        let id = 0;
        let value = "abc".to_string();
        let state = State::new();
        let config = Config::new();
        let mut session = Session::new();
        let result = regex.parse_generator(id, &value, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id, items: vec![Arg::String("abc".to_string())] });
        assert_eq!(result.leftover, "");
    }

    #[test]
    fn test_regex_choice() {
        let regex = Regex { value: "abc|def".to_string() };
        let id = 0;
        let value = "abc".to_string();
        let state = State::new();
        let config = Config::new();
        let mut session = Session::new();
        let result = regex.parse_generator(id, &value, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id, items: vec![Arg::String("abc".to_string())] });
        assert_eq!(result.leftover, "");
    }

    #[test]
    fn test_regex_float() {
        let regex = Regex { value: r"\d*\.\d+".to_string() };
        let id = 0;
        let value = "3.14".to_string();
        let state = State::new();
        let config = Config::new();
        let mut session = Session::new();
        let result = regex.parse_generator(id, &value, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id, items: vec![Arg::String("3.14".to_string())] });
        assert_eq!(result.leftover, "");
    }

    #[test]
    fn test_regex_quoted_string() {
        let regex = Regex { value: r#""[^"]*""#.to_string() };
        let id = 0;
        let value = r#""Hello, world!""#.to_string();
        let state = State::new();
        let config = Config::new();
        let mut session = Session::new();
        let result = regex.parse_generator(id, &value, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id, items: vec![Arg::String(r#""Hello, world!""#.to_string())] });
        assert_eq!(result.leftover, "");
    }

    #[test]
    fn test_regex_symbol() {
        let regex = Regex { value: r"[a-zA-Z_][a-zA-Z0-9_]*".to_string() };
        let id = 0;
        let value = "hello_world".to_string();
        let state = State::new();
        let config = Config::new();
        let mut session = Session::new();
        let result = regex.parse_generator(id, &value, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id, items: vec![Arg::String("hello_world".to_string())] });
        assert_eq!(result.leftover, "");
    }
}