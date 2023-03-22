use crate::base_traits::{Combinator, DefaultId};
use crate::combinator::backtrack::{
    persist_until_all_satisfied, recurse_with_initial_value, recurse_without_initial_value,
};
use crate::other::config::{Config, ResolveSymbol};
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::{Arg, PostponedInit};
use crate::other::session::Session;
use crate::other::state::{CarriedState, ImmutableState, MutableState};
use pyo3::prelude::*;

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Alias<Id> {
    pub arg: Id,
}

impl<Id> Alias<Id> {
    pub fn new(arg: Id) -> Self {
        Alias { arg }
    }
}

impl<Subject, MutableState, ImmutableState, Config, ResultValue, T>
    Combinator<Subject, MutableState, ImmutableState, Config, ResultValue> for Alias<DefaultId>
where
    Config: ResolveSymbol<T=T>,
    T: Combinator<Subject, MutableState, ImmutableState, Config, ResultValue>,
{
    fn parse_generator(
        &self,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult<ResultValue>, String> {
        let resolved = config.resolve_symbol(&self.arg).unwrap();
        return resolved.parse_generator(
            mutable_state,
            immutable_state,
            config,
            session,
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::base_traits::{Combinator, DefaultId};
    use crate::combinator::backtrack::{
        persist_until_all_satisfied, recurse_with_initial_value, recurse_without_initial_value,
    };
    use crate::other::config::{Config, ModifySymbolTable};
    use crate::other::parseresult::ParseResult;
    use crate::other::postponed_init::{Arg, PostponedInit};
    use crate::other::session::Session;
    use crate::other::state::{CarriedState, ImmutableState, MutableState};
    use crate::terminal::terminals::Literal;
    use pyo3::prelude::*;

    #[test]
    fn test_alias() {
        let string = "a".to_string();
        let mut config: Config<String, Literal> = Config::new(string.clone());
        let literal = Literal::new("a".to_string());
        let literal_id = config.add_symbol(literal);
        let alias = Alias::new(literal_id);
        let mut session = Session::default();
        let mut mutable_state = MutableState::new();
        let immutable_state: ImmutableState<String, Literal> = ImmutableState::new();
        let result =
            alias.parse_generator(&mut mutable_state, &immutable_state, &config, &mut session);
    }
}
