use crate::other::config::{Config, ModifySymbolTable};
use crate::other::parseresult::ParseResult;
use crate::other::session::Session;
use crate::other::state::{ImmutableState, MutableState};

pub type DefaultId = usize;

pub trait Combinator<Subject, MutableState, ImmutableState, Config, ResultValue> {
    fn parse_generator(
        &self,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult<ResultValue>, String>;
}

type ParseFn<MutableState, ImmutableState, Config, ResultValue> = dyn Fn(
    &mut MutableState,
    &ImmutableState,
    &Config,
    &mut Session,
) -> Result<ParseResult<ResultValue>, String>;

// auto impl Fn for Combinator
impl<Subject, MutableState, ImmutableState, Config, ResultValue>
    Combinator<Subject, MutableState, ImmutableState, Config, ResultValue> for ParseFn<MutableState, ImmutableState, Config, ResultValue>
{
    fn parse_generator(
        &self,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult<ResultValue>, String> {
        self(mutable_state, immutable_state, config, session)
    }
}

pub trait DefaultParseString {
    type ResultValue;
    fn parse_string(&self, input: &str) -> Result<ParseResult<Self::ResultValue>, String>;
}

impl<T> DefaultParseString for T
where
    T: Combinator<String, MutableState, ImmutableState<String, ()>, Config<String, ()>, String>,
{
    type ResultValue = String;
    fn parse_string(&self, input: &str) -> Result<ParseResult<Self::ResultValue>, String> {
        let mut session = Session::default();
        let mut config = Config::new(input.to_string());
        self.parse_generator(
            &mut MutableState::new(),
            &ImmutableState::new(),
            &config,
            &mut session,
        )
    }
}

pub trait DefaultParseStringWithSymbolTable<T, Id> {
    type ResultValue;
    fn parse_string_with_symbol_table(
        &self,
        input: &str,
        symbol_table: &[(Id, T)],
    ) -> Result<ParseResult<Self::ResultValue>, String>;
}

impl<T> DefaultParseStringWithSymbolTable<T, DefaultId> for T
where
    T: Combinator<
            String,
            MutableState,
            ImmutableState<String, T>,
            Config<String, T, DefaultId>,
            String,
        > + Clone,
{
    type ResultValue = String;
    fn parse_string_with_symbol_table(
        &self,
        input: &str,
        symbol_table: &[(DefaultId, T)],
    ) -> Result<ParseResult<Self::ResultValue>, String> {
        let mut session = Session::default();
        let mut config = Config::new(input.to_string());
        for (id, symbol) in symbol_table {
            config.set_symbol(*id, symbol.clone());
        }
        self.parse_generator(
            &mut MutableState::new(),
            &ImmutableState::new(),
            &config,
            &mut session,
        )
    }
}
