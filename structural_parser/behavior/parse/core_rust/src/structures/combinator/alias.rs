use crate::base_traits::{Combinator, Id};
use crate::combinator::backtrack::{
    persist_until_all_satisfied, recurse_with_initial_value, recurse_without_initial_value,
};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::{Arg, PostponedInit};
use crate::other::session::Session;
use crate::other::state::{CarriedState, ImmutableState, MutableState, ParseArgs};
use pyo3::prelude::*;


#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Alias {
    pub arg: Id,
}

impl Alias {
    pub fn new(arg: Id) -> Self {
        Alias { arg }
    }
}

trait SymbolTable<Key, Value> {
    fn resolve_symbol(&self, id: &Key) -> Option<&Value>;
}

impl<Subject: Sized, ResultValue: Sized, MutableState: Sized, ImmutableState: Sized, Config: Sized + SymbolTable<Id, dyn Combinator<Subject, ResultValue, MutableState, ImmutableState, Config>>> Combinator<Subject, ResultValue, MutableState, ImmutableState, Config> for Alias {
    fn parse_generator(
        &self,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult<ResultValue>, String> {
        return config.resolve_symbol(&self.arg).unwrap().parse_generator(
            mutable_state,
            immutable_state,
            config,
            session,
        );
    }
}
