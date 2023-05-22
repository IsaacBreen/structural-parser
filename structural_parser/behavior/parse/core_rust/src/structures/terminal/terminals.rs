use crate::base_traits::{Combinator, DefaultId};
use crate::other::config::{Config, HasSubject};
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::{Arg, PostponedInit};
use crate::other::session::Session;
use crate::other::state::{HasStringMatchState, ImmutableState, MutableState, TerminalResultMaker};
use fancy_regex;
use pyo3::prelude::*;

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct    Literal {
    pub(crate) value: String,
}

#[derive(Clone, Debug)]
pub struct Regex {
    pub(crate) regex: fancy_regex::Regex,
}

impl PartialEq for Regex {
    fn eq(&self, other: &Self) -> bool {
        self.regex.as_str() == other.regex.as_str()
    }
}


impl Literal {
    pub fn new(value: String) -> Self {
        Literal { value }
    }
}

impl Regex {
    pub fn new(value: String) -> Self {
        // Add the caret to the regex to make sure it matches from the beginning of the string
        Regex {
            regex: fancy_regex::Regex::new(&format!("^({})", value)).unwrap(),
        }
    }
}

impl<MutableState, ImmutableState, Config> Combinator<String, MutableState, ImmutableState, Config, String> for Literal where ImmutableState: TerminalResultMaker<String> + HasStringMatchState, Config: HasSubject<String> {
    fn parse_generator(
        &self,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult<String>, String> {
        let value = &config.get_subject()[immutable_state.get_string_match_state().index..];
        if value.starts_with(&self.value) {
            session.register_hit("Literal match");
            // Return the result
            immutable_state.make_result(self.value.clone(), self.value.len())
        } else {
            session.register_hit("Literal mismatch");
            Err("Mismatch".to_string())
        }
    }
}

impl<MutableState, ImmutableState, Config> Combinator<String, MutableState, ImmutableState, Config, String> for Regex where ImmutableState: TerminalResultMaker<String> + HasStringMatchState, Config: HasSubject<String> {
    fn parse_generator(
        &self,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult<String>, String> {
        let value = &config.get_subject()[immutable_state.get_string_match_state().index..];
        let result = self.regex.find(value).unwrap();
        if let Some(matches) = result {
            session.register_hit("Regex match");
            // Return the result
            immutable_state.make_result(matches.as_str().to_string(), matches.end())
        } else {
            session.register_hit("Regex mismatch");
            Err("Mismatch".to_string())
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::base_traits::Combinator;
    use crate::other::config::Config;
    use crate::other::postponed_init::{Arg, PostponedInit};
    use crate::other::session::Session;

    #[test]
    fn test_literal_abc() {
        let literal = Literal { value: "abc".to_string() };
        let id = 0;
        let value = "abc".to_string();
        let mut mutable_state = MutableState::new();
        let immutable_state: ImmutableState<String, Literal> = ImmutableState::new();
        let config: Config<String, Literal> = Config::new(value);
        let mut session = Session::default();
        let result = Literal::parse_generator(&literal, &mut mutable_state, &immutable_state, &config, &mut session)
            .unwrap();
        assert_eq!(result.value, String::from("abc"));
        assert_eq!(result.carried.string_match_state.get_leftover(config.subject.as_str()), "");
    }

    #[test]
    fn test_regex_abc() {
        let regex = Regex::new("abc".to_string());
        let id = 0;
        let value = "abc".to_string();
        let mut mutable_state = MutableState::new();
        let immutable_state: ImmutableState<String, Regex> = ImmutableState::new();
        let config: Config<String, Literal> = Config::new(value);
        let mut session = Session::default();
        let result = Regex::parse_generator(&regex, &mut mutable_state, &immutable_state, &config, &mut session)
            .unwrap();
        assert_eq!(result.value, String::from("abc"));
        assert_eq!(result.carried.string_match_state.get_leftover(config.subject.as_str()), "");
    }

    #[test]
    fn test_regex_choice() {
        let regex = Regex::new("abc|def".to_string());
        let id = 0;
        let value = "abc".to_string();
        let mut mutable_state = MutableState::new();
        let immutable_state: ImmutableState<String, Regex> = ImmutableState::new();
        let config: Config<String, Regex> = Config::new(value);
        let mut session = Session::default();
        let result = regex
            .parse_generator(&mut mutable_state, &immutable_state, &config, &mut session)
            .unwrap();
        assert_eq!(result.value, String::from("abc"));
        assert_eq!(result.carried.string_match_state.get_leftover(config.subject.as_str()), "");
    }

    #[test]
    fn test_regex_float() {
        let regex = Regex::new(r"\d*\.\d+".to_string());
        let id = 0;
        let value = "3.14".to_string();
        let mut mutable_state = MutableState::new();
        let immutable_state: ImmutableState<String, Regex> = ImmutableState::new();
        let config: Config<String, Regex> = Config::new(value);
        let mut session = Session::default();
        let result = regex
            .parse_generator(&mut mutable_state, &immutable_state, &config, &mut session)
            .unwrap();
        assert_eq!(result.value, String::from("3.14"));
        assert_eq!(result.carried.string_match_state.get_leftover(config.subject.as_str()), "");
    }

    #[test]
    fn test_regex_quoted_string() {
        let regex = Regex::new(r#""[^"]*""#.to_string());
        let id = 0;
        let value = r#""Hello, world!""#.to_string();
        let mut mutable_state = MutableState::new();
        let immutable_state: ImmutableState<String, Regex> = ImmutableState::new();
        let config: Config<String, Regex> = Config::new(value);
        let mut session = Session::default();
        let result = regex
            .parse_generator(&mut mutable_state, &immutable_state, &config, &mut session)
            .unwrap();
        assert_eq!(result.value, String::from(r#""Hello, world!""#));
        assert_eq!(result.carried.string_match_state.get_leftover(config.subject.as_str()), "");
    }

    #[test]
    fn test_regex_symbol() {
        let regex = Regex::new(r"[a-zA-Z_][a-zA-Z0-9_]*".to_string());
        let id = 0;
        let value = "hello_world".to_string();
        let mut mutable_state = MutableState::new();
        let immutable_state: ImmutableState<String, Regex> = ImmutableState::new();
        let config: Config<String, Regex> = Config::new(value);
        let mut session = Session::default();
        let result = regex
            .parse_generator(&mut mutable_state, &immutable_state, &config, &mut session)
            .unwrap();
        assert_eq!(result.value, String::from("hello_world"));
        assert_eq!(result.carried.string_match_state.get_leftover(config.subject.as_str()), "");
    }
}
