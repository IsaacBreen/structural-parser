use crate::base_traits::{Combinator, DefaultId};
use crate::combinator::backtrack::{
    persist_until_all_satisfied, recurse_with_initial_value, recurse_without_initial_value,
};
use crate::other::config::Config;
use crate::other::controlflowmanager::{
    HasControlFlowManagerImmutableState, HasControlFlowManagerMutableState,
};
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::{PostponedInit};
use crate::other::session::Session;
use crate::other::state::{AdvanceState, CarriedState, HasGetCarriedState, HasGetCarriedStateMut, ImmutableState, MutableState};
use pyo3::prelude::*;
use std::marker::PhantomData;
use std::ops::Index;

trait ArrayLike {
    type Item;
    fn len(&self) -> usize;
    fn get(&self, i: usize) -> &Self::Item;
    fn get_mut(&mut self, i: usize) -> &mut Self::Item;
}

impl<T> ArrayLike for Vec<T> {
    type Item = T;
    fn len(&self) -> usize {
        self.len()
    }
    fn get(&self, i: usize) -> &Self::Item {
        &self[i]
    }
    fn get_mut(&mut self, i: usize) -> &mut Self::Item {
        &mut self[i]
    }
}

impl<T> ArrayLike for [T] {
    type Item = T;
    fn len(&self) -> usize {
        self.len()
    }
    fn get(&self, i: usize) -> &Self::Item {
        &self[i]
    }
    fn get_mut(&mut self, i: usize) -> &mut Self::Item {
        &mut self[i]
    }
}

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Choice<Args> {
    pub args: Args,
}

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Sequence<Args> {
    pub args: Args,
}

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Repeat<Arg> {
    pub arg: Arg,
}

#[derive(PartialEq, Eq, Clone, Debug)]
pub struct RecursionGuard<Arg> {
    pub arg: Arg,
}

impl<Args> Choice<Args> {
    pub fn new(args: Args) -> Self {
        Choice { args }
    }
}

impl<Args> Sequence<Args> {
    pub fn new(args: Args) -> Self {
        Sequence { args }
    }
}

impl<Arg> Repeat<Arg> {
    pub fn new(arg: Arg) -> Self {
        Repeat { arg }
    }
}

impl<Arg> RecursionGuard<Arg> {
    pub fn new(arg: Arg) -> Self {
        RecursionGuard { arg }
    }
}

impl<Args, Arg, Subject, MutableState, ImmutableState, Config, ResultValue>
    Combinator<Subject, MutableState, ImmutableState, Config, Vec<ResultValue>> for Sequence<Args>
where
    Args: ArrayLike<Item = Arg>,
    Arg: Combinator<Subject, MutableState, ImmutableState, Config, ResultValue>,
    ImmutableState: AdvanceState<ResultValue> + HasGetCarriedState + HasGetCarriedStateMut + HasControlFlowManagerImmutableState + Clone,
    MutableState: HasControlFlowManagerMutableState,
{
    fn parse_generator(
        &self,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult<Vec<ResultValue>>, String> {
        session.register_hit("Call: Sequence::parse_generator");

        let parse =
            |i: usize, mutable_state: &mut MutableState, immutable_state: &ImmutableState| {
                let arg = &self.args.get(i);
                arg.parse_generator(mutable_state, immutable_state, config, session)
            };

        let state_step = |immutable_state: &mut ImmutableState,
                          result: &ParseResult<ResultValue>| {
            immutable_state.advance(result);
        };

        let combine_result_values = |result_values: Vec<ResultValue>| -> Vec<ResultValue> {
            result_values
        };

        persist_until_all_satisfied(
            self.args.len(),
            mutable_state,
            immutable_state,
            parse,
            state_step,
            combine_result_values,
        )
    }
}

impl<Arg, Subject, MutableState, ImmutableState, Config, ResultValue>
    Combinator<Subject, MutableState, ImmutableState, Config, Vec<ResultValue>> for Repeat<Arg>
where
    Arg: Combinator<Subject, MutableState, ImmutableState, Config, ResultValue>,
    ImmutableState: HasGetCarriedState + HasGetCarriedStateMut + HasControlFlowManagerImmutableState + AdvanceState<ResultValue> + Clone,
    MutableState: HasControlFlowManagerMutableState,
{
    fn parse_generator(
        &self,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult<Vec<ResultValue>>, String> {
        session.register_hit("Call: Repeat::parse_generator");

        let state_step = |immutable_state: &mut ImmutableState,
                          result: &ParseResult<ResultValue>| {
            // TODO: Shouldn't be necessary to clone. Update state_step to take in only what it needs from the result (which should just be the carried state).
            immutable_state.advance(&result);
        };

        let combine_result_values =
            |result_values: Vec<ResultValue>| -> Vec<ResultValue> { result_values };

        let parse_inner = |mutable_state: &mut MutableState,
                           immutable_state: &ImmutableState|
         -> Result<ParseResult<ResultValue>, String> {
            // Parse with the inner combinator
            self.arg.parse_generator(
                mutable_state,
                immutable_state,
                config,
                session,
            )
        };

        recurse_with_initial_value(
            mutable_state,
            immutable_state,
            parse_inner,
            state_step,
            &combine_result_values,
            true,
        )
    }
}

impl<Args, Arg, Subject, MutableState, ImmutableState, Config, ResultValue>
    Combinator<Subject, MutableState, ImmutableState, Config, ResultValue> for Choice<Args>
where
    Args: ArrayLike<Item = Arg>,
    Arg: Combinator<Subject, MutableState, ImmutableState, Config, ResultValue>,
    ImmutableState: Clone + HasGetCarriedState + HasGetCarriedStateMut + HasControlFlowManagerImmutableState,
    MutableState: HasControlFlowManagerMutableState,
{
    fn parse_generator(
        &self,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult<ResultValue>, String> {
        session.register_hit("Call: Choice::make_choice");

        let mut immutable_state = immutable_state.clone();

        pub fn get_most_significant_bit(x: usize) -> usize {
            let mut x = x;
            let mut msb = 0;
            while x > 0 {
                x >>= 1;
                msb += 1;
            }
            msb
        }

        immutable_state
            .get_carried_state_mut()
            .flow
            .alloc(mutable_state.get_control_flow_manager_mutable_state_mut(), get_most_significant_bit(self.args.len()));

        loop {
            let i = immutable_state
                .get_carried_state()
                .flow
                .get(mutable_state.get_control_flow_manager_mutable_state_mut(), immutable_state.get_carried_state().flow.cursor);

            if i >= self.args.len() {
                debug_assert!(!immutable_state.get_carried_state_mut().flow.backtracking());
                return Err("Backtrack".to_string());
            }


            let result = self.args.get(i).parse_generator(mutable_state, &immutable_state, config, session);

            if result.is_ok() {
                session.register_hit("Choice::make_choice: Success");
                return result;
            }

            if i + 1 == self.args.len() {
                return result;
            }

            let cursor = immutable_state.get_carried_state_mut().flow.cursor;
            immutable_state.get_control_flow_manager_immutable_state_mut().forget_subsequent(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), cursor).increment(&mut mutable_state.get_control_flow_manager_mutable_state_mut(), cursor);
            session.register_hit("Choice::make_choice: Backtrack");
        }
    }
}

// impl<Arg, Subject, MutableState, ImmutableState, Config, ResultValue>
//     Combinator<Subject, MutableState, ImmutableState, Config, ResultValue> for RecursionGuard<Arg>
// {
//     fn parse_generator(
//         &self,
//         mutable_state: &mut MutableState,
//         immutable_state: &ImmutableState,
//         config: &Config,
//         session: &mut Session,
//     ) -> Result<ParseResult<ResultValue>, String> {
        // todo!()
        //session.register_hit("Call: Choice::parse_generator");
        //
        //// Left-inject
        //if let Some((
        //    ParseArgs { value: left_inject_string_state, to: left_inject_arg },
        //    left_inject_result,
        //)) = &immutable_state.left_inject
        //{
        //    if *left_inject_string_state == immutable_state.carried.string_match_state
        //        && *left_inject_arg ==  Box::new(self)
        //    {
        //        session.register_hit("Left-inject");
        //
        //        return Ok(ParseResult {
        //            carried: CarriedState {
        //                string_match_state: left_inject_result.carried.string_match_state.clone(),
        //                flow: immutable_state.carried.flow.clone(),
        //            },
        //            value: left_inject_result.value.clone(),
        //        });
        //    }
        //}
        //
        //// Skip
        //if immutable_state.skip.contains(&ParseArgs {
        //    value: immutable_state.carried.string_match_state.clone(),
        //    to: Box::new(self),
        //}) {
        //    session.register_hit("Skip");
        //    return Err("Mismatch".to_string());
        //}
        //
        //let mut immutable_state = immutable_state.clone();
        //
        //immutable_state.skip.push(ParseArgs {
        //    value: immutable_state.carried.string_match_state.clone(),
        //    to: Box::new(self),
        //});
        //
        //if immutable_state.skip.len() > session.get_stat("max skip length") as usize {
        //    session.set_stat("max skip length", immutable_state.skip.len() as i32);
        //}
        //
        //let state_step = |immutable_state: &mut ImmutableState, result: &ParseResult<ResultValue>| {
        //    immutable_state.left_inject = Option::from((
        //        ParseArgs {
        //            value: immutable_state.carried.string_match_state.clone(),
        //            to: Box::new(self),
        //        },
        //        result.clone(),
        //    ));
        //    immutable_state.carried.flow = result.carried.flow.clone();
        //};
        //
        //let combine_result_values = |result_values: Vec<PostponedInit>| -> PostponedInit {
        //    let result_value_last = result_values.into_iter().last().unwrap();
        //    result_value_last
        //};
        //
        //let parse = |mutable_state: &mut MutableState,
        //                   immutable_state: &ImmutableState|
        // -> Result<ParseResult<ResultValue>, String> {
        //    self.arg.parse_generator(mutable_state, immutable_state, config, session)
        //};
        //
        //recurse_without_initial_value(
        //    mutable_state,
        //    &immutable_state,
        //    config,
        //    state_step,
        //    &combine_result_values,
        //    false,
        //)
//     }
// }

#[cfg(test)]
mod tests {
    use super::*;
    use crate::base_traits::{Combinator, DefaultId};
    use crate::other::config::{Config, ModifySymbolTable};
    use crate::other::postponed_init::{Arg, PostponedInit};
    use crate::other::session::Session;
    use crate::other::state::{ImmutableState, MutableState};
    use crate::terminal::terminals::{Literal, Regex};
    use crate::terminal::none::NoneProxy;
    use std::collections::HashMap;
    use std::fs::File;
    use std::io::Read;
    use test_case::test_case;
    use fancy_regex;
    use crate::combinator::alias::Alias;
    use crate::terminal::token::Token;


    #[test]
    fn test_sequence() {
        let literal1 = Literal { value: "abc".to_string() };
        let literal2 = Literal { value: "def".to_string() };
        let sequence = Sequence { args: vec![literal1, literal2] };
        let mut session = Session::default();
        let mut mutable_state = MutableState::new();
        let immutable_state: ImmutableState<String, Literal> = ImmutableState::new();
        let string = "abcdef".to_string();
        let symbol_table: HashMap<DefaultId, Literal> = HashMap::new();
        let mut config: Config<String, ()> = Config::new(string);
        let result = sequence
            .parse_generator(&mut mutable_state, &immutable_state, &config, &mut session)
            .unwrap();

        assert_eq!(
            result.value,
            vec![
                "abc".to_string(),
                "def".to_string(),
            ]
        );
        assert_eq!(
            result.carried.string_match_state.get_leftover(config.subject.as_str()),
            "".to_string()
        );

        session.pretty_print();
    }

    // #[test]
    // fn test_choice() {
    //    let literal1 = Literal { value: "abc".to_string() };
    //    let literal2 = Literal { value: "def".to_string() };
    //    let choice = Choice { args: vec![0, 1] };
    //    let symbol_table: HashMap<Id, Box<dyn Combinator>> = vec![literal1, literal2]
    //        .into_iter()
    //        .enumerate()
    //        .map(|(i, x)| (i as Id, Box::new(x) as Box<dyn Combinator>))
    //        .collect();
    //    let mut session = Session::default();
    //    let mut mutable_state = MutableState::new();
    //    let immutable_state = ImmutableState::new();
    //    let string = "abcdef".to_string();
    //    let mut config = Config { symbol_table, subject: string };
    //
    //    let result = choice
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 2,
    //            items: vec![Arg::PostponedInit(PostponedInit {
    //                id: 0,
    //                items: vec![Arg::String("abc".to_string())],
    //            })],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "def".to_string()
    //    );
    //
    //    let string = "def".to_string();
    //    config.subject = string;
    //    let result = choice
    //        .parse_generator(&mut mutable_state, &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 2,
    //            items: vec![Arg::PostponedInit(PostponedInit {
    //                id: 1,
    //                items: vec![Arg::String("def".to_string())],
    //            })],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    // }

    #[test]
    fn test_choice() {
        let literal1 = Literal { value: "abc".to_string() };
        let literal2 = Literal { value: "def".to_string() };
        let choice = Choice { args: vec![literal1, literal2] };
        let mut session = Session::default();
        let mut mutable_state = MutableState::new();
        let immutable_state: ImmutableState<String, Literal> = ImmutableState::new();
        let string = "abcdef".to_string();
        let mut config: Config<String, ()> = Config::new(string);

        let result = choice
            .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
            .unwrap();
        assert_eq!(
            result.value,
            "abc".to_string()
        );

        assert_eq!(
            result.carried.string_match_state.get_leftover(config.subject.as_str()),
            "def".to_string()
        );

        let string = "def".to_string();
        config.subject = string;
        let result = choice
            .parse_generator(&mut mutable_state, &immutable_state, &config, &mut session)
            .unwrap();

        assert_eq!(
            result.value,
            "def".to_string()
        );

        assert_eq!(
            result.carried.string_match_state.get_leftover(config.subject.as_str()),
            "".to_string()
        );
    }


    //#[test]
    //fn test_repeat() {
    //    let literal1 = Literal { value: "abc".to_string() };
    //    let repeat = Repeat { arg: 0 };
    //    let symbol_table = vec![literal1]
    //        .into_iter()
    //        .enumerate()
    //        .map(|(i, x)| (i as Id, Box::new(x) as Box<dyn Combinator>))
    //        .collect();
    //    let mut session = Session::default();
    //    let mutable_state = MutableState::new();
    //    let immutable_state = ImmutableState::new();
    //    let mut config = Config { symbol_table, subject: "".to_string() };
    //
    //     let string = "";
    //     let result = repeat
    //         .parse_generator(1, &mut mutable_state.clone(), &immutable_state,&config, &mut session)
    //         .unwrap();
    //     assert_eq!(
    //         result.value,
    //         PostponedInit {
    //             id: 1,
    //             items: vec![],
    //         }
    //     );
    //     assert_eq!(
    //         result
    //             .carried
    //             .string_match_state
    //             .get_leftover(config.string.as_str()),
    //         "".to_string()
    //     );
    //
    //    let string = "abc";
    //    config.subject = string.to_string();
    //    let result = repeat
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 1,
    //            items: vec![Arg::PostponedInit(PostponedInit {
    //                id: 0,
    //                items: vec![Arg::String("abc".to_string())],
    //            })],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "abcabc";
    //    config.subject = string.to_string();
    //    let result = repeat
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 1,
    //            items: vec![
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 0,
    //                    items: vec![Arg::String("abc".to_string())],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 0,
    //                    items: vec![Arg::String("abc".to_string())],
    //                }),
    //            ],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "abcabcabc";
    //    config.subject = string.to_string();
    //    let result = repeat
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 1,
    //            items: vec![
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 0,
    //                    items: vec![Arg::String("abc".to_string())],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 0,
    //                    items: vec![Arg::String("abc".to_string())],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 0,
    //                    items: vec![Arg::String("abc".to_string())],
    //                }),
    //            ],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "def";
    //    config.subject = string.to_string();
    //    let result = repeat
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(result.value, PostponedInit { id: 1, items: vec![] });
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "def".to_string()
    //    );
    //
    //    let string = "abcdef";
    //    config.subject = string.to_string();
    //    let result = repeat
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 1,
    //            items: vec![Arg::PostponedInit(PostponedInit {
    //                id: 0,
    //                items: vec![Arg::String("abc".to_string())],
    //            })],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "def".to_string()
    //    );
    //
    //    let string = "abcab";
    //    config.subject = string.to_string();
    //    let result = repeat
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 1,
    //            items: vec![Arg::PostponedInit(PostponedInit {
    //                id: 0,
    //                items: vec![Arg::String("abc".to_string())],
    //            })],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "ab".to_string()
    //    );
    //
    //    for i in 0..5 {
    //        let string = "abc".repeat(i) + "ab";
    //        config.subject = string.to_string();
    //        let result = repeat
    //            .parse_generator(
    //                &mut mutable_state.clone(),
    //                &immutable_state,
    //                &config,
    //                &mut session,
    //            )
    //            .unwrap();
    //        assert_eq!(
    //            result.value,
    //            PostponedInit {
    //                id: 1,
    //                items: vec![
    //                    Arg::PostponedInit(PostponedInit {
    //                        id: 0,
    //                        items: vec![Arg::String("abc".to_string())],
    //                    });
    //                    i
    //                ],
    //            }
    //        );
    //        assert_eq!(
    //            result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //            "ab".to_string()
    //        );
    //    }
    //}


    #[test]
    fn test_repeat() {
        let literal1 = Literal { value: "abc".to_string() };
        let repeat = Repeat { arg: literal1 };
        let mut session = Session::default();
        let mut mutable_state = MutableState::new();
        let immutable_state: ImmutableState<String, Literal> = ImmutableState::new();
        let mut config: Config<String, ()> = Config::new("".to_string());

         let string = "";
         let result = repeat
             .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
             .unwrap();
            assert_eq!(
                result.value,
                Vec::<String>::new()
            );
            assert_eq!(
                result.carried.string_match_state.get_leftover(config.subject.as_str()),
                "".to_string()
            );

        let string = "abc";
        config.subject = string.to_string();
        let result = repeat
            .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
            .unwrap();
        assert_eq!(
            result.value,
            vec!["abc".to_string()]
        );
        assert_eq!(
            result.carried.string_match_state.get_leftover(config.subject.as_str()),
            "".to_string()
        );

        let string = "abcabc";
        config.subject = string.to_string();
        let result = repeat
            .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
            .unwrap();
        assert_eq!(
            result.value,
            vec!["abc".to_string(), "abc".to_string()]
        );
        assert_eq!(
            result.carried.string_match_state.get_leftover(config.subject.as_str()),
            "".to_string()
        );

        let string = "abcabcabc";
        config.subject = string.to_string();
        let result = repeat
            .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
            .unwrap();
        assert_eq!(
            result.value,
            vec!["abc".to_string(), "abc".to_string(), "abc".to_string()]
        );
        assert_eq!(
            result.carried.string_match_state.get_leftover(config.subject.as_str()),
            "".to_string()
        );

        let string = "def";
        config.subject = string.to_string();
        let result = repeat
            .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
            .unwrap();
        assert_eq!(result.value, Vec::<String>::new());
        assert_eq!(
            result.carried.string_match_state.get_leftover(config.subject.as_str()),
            "def".to_string()
        );

        let string = "abcdef";
        config.subject = string.to_string();
        let result = repeat
            .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
            .unwrap();
        assert_eq!(
            result.value,
            vec!["abc".to_string()]
        );
        assert_eq!(
            result.carried.string_match_state.get_leftover(config.subject.as_str()),
            "def".to_string()
        );

        let string = "abcab";
        config.subject = string.to_string();
        let result = repeat
            .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
            .unwrap();
        assert_eq!(
            result.value,
            vec!["abc".to_string()]
        );
        assert_eq!(
            result.carried.string_match_state.get_leftover(config.subject.as_str()),
            "ab".to_string()
        );

        for i in 0..5 {
            let string = "abc".repeat(i) + "ab";
            config.subject = string.to_string();
            let result = repeat
                .parse_generator(
                    &mut mutable_state.clone(),
                    &immutable_state,
                    &config,
                    &mut session,
                )
                .unwrap();
            assert_eq!(
                result.value,
                vec!["abc".to_string(); i]
            );
            assert_eq!(
                result.carried.string_match_state.get_leftover(config.subject.as_str()),
                "ab".to_string()
            );
        }
    }

    //#[test]
    //fn test_recursive_b_ba_baa_baaa_etc() {
    //    let literal1 = Literal { value: "a".to_string() };
    //    let literal2 = Literal { value: "b".to_string() };
    //    let choice = Choice { args: vec![3, 1] };
    //    let sequence = Sequence { args: vec![4, 0] };
    //    let class = Sequence { args: vec![2] };
    //    let end = Literal { value: "\0".to_string() };
    //    let start = Sequence { args: vec![4, 5] };
    //
    //    let symbol_table = vec![
    //        Box::new(literal1) as Box<dyn Combinator>,
    //        Box::new(literal2) as Box<dyn Combinator>,
    //        Box::new(choice) as Box<dyn Combinator>,
    //        Box::new(sequence) as Box<dyn Combinator>,
    //        Box::new(class) as Box<dyn Combinator>,
    //        Box::new(end) as Box<dyn Combinator>,
    //    ]
    //    .into_iter()
    //    .enumerate()
    //    .map(|(i, x)| (i as Id, x))
    //    .collect();
    //    let mut session = Session::default();
    //    let mutable_state = MutableState::new();
    //    let immutable_state = ImmutableState::new();
    //    let mut config = Config { symbol_table, subject: "".to_string() };
    //
    //    for i in 0..10 {
    //        let string = "b".to_string() + &"a".repeat(i) + "\0";
    //        config.subject = string.to_string();
    //        let result = start
    //            .parse_generator(
    //                &mut mutable_state.clone(),
    //                &immutable_state,
    //                &config,
    //                &mut session,
    //            )
    //            .unwrap();
    //
    //        fn construct_expected_without_end(i: usize) -> PostponedInit {
    //            if i == 0 {
    //                PostponedInit {
    //                    id: 4,
    //                    items: vec![Arg::PostponedInit(PostponedInit {
    //                        id: 2,
    //                        items: vec![Arg::PostponedInit(PostponedInit {
    //                            id: 1,
    //                            items: vec![Arg::String("b".to_string())],
    //                        })],
    //                    })],
    //                }
    //            } else {
    //                PostponedInit {
    //                    id: 4,
    //                    items: vec![Arg::PostponedInit(PostponedInit {
    //                        id: 2,
    //                        items: vec![Arg::PostponedInit(PostponedInit {
    //                            id: 3,
    //                            items: vec![
    //                                Arg::PostponedInit(construct_expected_without_end(i - 1)),
    //                                Arg::PostponedInit(PostponedInit {
    //                                    id: 0,
    //                                    items: vec![Arg::String("a".to_string())],
    //                                }),
    //                            ],
    //                        })],
    //                    })],
    //                }
    //            }
    //        }
    //
    //        fn construct_expected(i: usize) -> PostponedInit {
    //            PostponedInit {
    //                id: 7,
    //                items: vec![
    //                    Arg::PostponedInit(construct_expected_without_end(i)),
    //                    Arg::PostponedInit(PostponedInit {
    //                        id: 5,
    //                        items: vec![Arg::String("\0".to_string())],
    //                    }),
    //                ],
    //            }
    //        }
    //
    //        assert_eq!(result.value, construct_expected(i));
    //        assert_eq!(
    //            result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //            "".to_string()
    //        );
    //    }
    //
    //    session.pretty_print();
    //}


    #[test]
    fn test_recursive_b_ba_baa_baaa_etc() {
        let mut config = Config::new("".to_string());

        let literal1 = Literal { value: "a".to_string() };
        let literal2 = Literal { value: "b".to_string() };
        let sequence_id = config.reserve_id();
        let sequence_alias = Alias::new(sequence_id);
        let choice = Choice { args: (sequence_alias, literal2) };
        let sequence = Sequence { args: (choice, literal1) };

        let mut session = Session::default();
        let mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();

        config.subject = "b".to_string();
        let result = sequence
            .parse_generator(
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(result.value, "b".to_string());
    }



    //// def test_recursive_c_ca_cb_caa_cab_cba_cbb_etc():
    ////     @dataclass(frozen=True)
    ////     class X:
    ////         x: Union[tuple[X, Literal["a"]], tuple[X, Literal["b"]], Literal["c"]]
    ////
    ////         def __post_init__(self):
    ////             # Some extra validation to make sure the class is being initialized correctly
    ////             assert isinstance(self.x, tuple) and isinstance(self.x[0], X) and self.x[1] in ("a", "b") or self.x == "c"
    ////
    ////     execute_test_case(TestCase(cls=X, string="c", expected=X(x="c")))
    ////     execute_test_case(TestCase(cls=X, string="ca", expected=X(x=(X(x="c"), "a"))))
    ////     execute_test_case(TestCase(cls=X, string="cb", expected=X(x=(X(x="c"), "b"))))
    ////     execute_test_case(TestCase(cls=X, string="caa", expected=X(x=(X(x=(X(x="c"), "a")), "a"))))
    ////     execute_test_case(TestCase(cls=X, string="cab", expected=X(x=(X(x=(X(x="c"), "a")), "b"))))
    ////     execute_test_case(TestCase(cls=X, string="cba", expected=X(x=(X(x=(X(x="c"), "b")), "a"))))
    ////     execute_test_case(TestCase(cls=X, string="cbb", expected=X(x=(X(x=(X(x="c"), "b")), "b"))))
    ////     execute_test_case(TestCase(cls=X, string="caaa", expected=X(x=(X(x=(X(x=(X(x="c"), "a")), "a")), "a"))))

    //#[test]
    //fn test_recursive_c_ca_cb_caa_cab_cba_cbb_etc() {
    //    let literal1 = Literal { value: "a".to_string() };
    //    let literal2 = Literal { value: "b".to_string() };
    //    let literal3 = Literal { value: "c".to_string() };
    //    let choice = Choice { args: vec![4, 5, 2] };
    //    let sequence1 = Sequence { args: vec![3, 0] };
    //    let sequence2 = Sequence { args: vec![3, 1] };
    //    let end = Literal { value: "\0".to_string() };
    //    let start = Sequence { args: vec![3, 6] };
    //
    //    let symbol_table = vec![
    //        Box::new(literal1) as Box<dyn Combinator>,
    //        Box::new(literal2) as Box<dyn Combinator>,
    //        Box::new(literal3) as Box<dyn Combinator>,
    //        Box::new(choice) as Box<dyn Combinator>,
    //        Box::new(sequence1) as Box<dyn Combinator>,
    //        Box::new(sequence2) as Box<dyn Combinator>,
    //        Box::new(end) as Box<dyn Combinator>,
    //    ]
    //    .into_iter()
    //    .enumerate()
    //    .map(|(i, x)| (i as Id, x))
    //    .collect();
    //    let mut session = Session::default();
    //    let mutable_state = MutableState::new();
    //    let immutable_state = ImmutableState::new();
    //    let mut config = Config { symbol_table, subject: "".to_string() };
    //
    //    for i in 0..5 {
    //        let string = "c".to_string() + &"a".repeat(i) + "\0";
    //        config.subject = string.to_string();
    //        let result = start
    //            .parse_generator(
    //                &mut mutable_state.clone(),
    //                &immutable_state,
    //                &config,
    //                &mut session,
    //            )
    //            .unwrap();
    //
    //        fn construct_expected_without_end(i: usize) -> PostponedInit {
    //            if i == 0 {
    //                PostponedInit {
    //                    id: 3,
    //                    items: vec![Arg::PostponedInit(PostponedInit {
    //                        id: 2,
    //                        items: vec![Arg::String("c".to_string())],
    //                    })],
    //                }
    //            } else {
    //                PostponedInit {
    //                    id: 3,
    //                    items: vec![Arg::PostponedInit(PostponedInit {
    //                        id: 4,
    //                        items: vec![
    //                            Arg::PostponedInit(construct_expected_without_end(i - 1)),
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 0,
    //                                items: vec![Arg::String("a".to_string())],
    //                            }),
    //                        ],
    //                    })],
    //                }
    //            }
    //        }
    //
    //        fn construct_expected(i: usize) -> PostponedInit {
    //            PostponedInit {
    //                id: 7,
    //                items: vec![
    //                    Arg::PostponedInit(construct_expected_without_end(i)),
    //                    Arg::PostponedInit(PostponedInit {
    //                        id: 6,
    //                        items: vec![Arg::String("\0".to_string())],
    //                    }),
    //                ],
    //            }
    //        }
    //
    //        assert_eq!(result.value, construct_expected(i));
    //        assert_eq!(
    //            result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //            "".to_string()
    //        );
    //    }
    //}
    //
    //// def test_recursive_double_backtracking():
    ////     @dataclass(frozen=True)
    ////     class X:
    ////         x: Union[tuple[X, Literal["a"]], Literal["b"], Literal["c"]]
    ////
    ////     execute_test_case(TestCase(cls=X, string="b", expected=X(x="b")))
    ////     execute_test_case(TestCase(cls=X, string="c", expected=X(x="c")))
    ////     execute_test_case(TestCase(cls=X, string="ba", expected=X(x=(X(x="b"), "a"))))
    ////     execute_test_case(TestCase(cls=X, string="ca", expected=X(x=(X(x="c"), "a"))))
    ////     execute_test_case(TestCase(cls=X, string="baa", expected=X(x=(X(x=(X(x="b"), "a")), "a"))))
    ////     execute_test_case(TestCase(cls=X, string="caa", expected=X(x=(X(x=(X(x="c"), "a")), "a"))))
    //
    //#[test]
    //fn test_recursive_double_backtracking() {
    //    let literal1 = Literal { value: "a".to_string() };
    //    let literal2 = Literal { value: "b".to_string() };
    //    let literal3 = Literal { value: "c".to_string() };
    //    let choice = Choice { args: vec![4, 1, 2] };
    //    let sequence1 = Sequence { args: vec![3, 0] };
    //    let end = Literal { value: "\0".to_string() };
    //    let start = Sequence { args: vec![3, 5] };
    //
    //    let symbol_table = vec![
    //        Box::new(literal1) as Box<dyn Combinator>,
    //        Box::new(literal2) as Box<dyn Combinator>,
    //        Box::new(literal3) as Box<dyn Combinator>,
    //        Box::new(choice) as Box<dyn Combinator>,
    //        Box::new(sequence1) as Box<dyn Combinator>,
    //        Box::new(end) as Box<dyn Combinator>,
    //    ]
    //    .into_iter()
    //    .enumerate()
    //    .map(|(i, x)| (i as Id, x))
    //    .collect();
    //    let mut session = Session::default();
    //    let mut mutable_state = MutableState::new();
    //    let immutable_state = ImmutableState::new();
    //    let mut config = Config { symbol_table, subject: "".to_string() };
    //
    //    let string = "b".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 6,
    //            items: vec![
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 3,
    //                    items: vec![Arg::PostponedInit(PostponedInit {
    //                        id: 1,
    //                        items: vec![Arg::String("b".to_string())],
    //                    })],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 5,
    //                    items: vec![Arg::String("\0".to_string())],
    //                }),
    //            ],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "c".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 6,
    //            items: vec![
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 3,
    //                    items: vec![Arg::PostponedInit(PostponedInit {
    //                        id: 2,
    //                        items: vec![Arg::String("c".to_string())],
    //                    })],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 5,
    //                    items: vec![Arg::String("\0".to_string())],
    //                }),
    //            ],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "ba".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 6,
    //            items: vec![
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 3,
    //                    items: vec![Arg::PostponedInit(PostponedInit {
    //                        id: 4,
    //                        items: vec![
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 3,
    //                                items: vec![Arg::PostponedInit(PostponedInit {
    //                                    id: 1,
    //                                    items: vec![Arg::String("b".to_string())],
    //                                })],
    //                            }),
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 0,
    //                                items: vec![Arg::String("a".to_string())],
    //                            }),
    //                        ],
    //                    })],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 5,
    //                    items: vec![Arg::String("\0".to_string())],
    //                }),
    //            ],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "ca".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 6,
    //            items: vec![
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 3,
    //                    items: vec![Arg::PostponedInit(PostponedInit {
    //                        id: 4,
    //                        items: vec![
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 3,
    //                                items: vec![Arg::PostponedInit(PostponedInit {
    //                                    id: 2,
    //                                    items: vec![Arg::String("c".to_string())],
    //                                })],
    //                            }),
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 0,
    //                                items: vec![Arg::String("a".to_string())],
    //                            }),
    //                        ],
    //                    })],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 5,
    //                    items: vec![Arg::String("\0".to_string())],
    //                }),
    //            ],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "baa".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 6,
    //            items: vec![
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 3,
    //                    items: vec![Arg::PostponedInit(PostponedInit {
    //                        id: 4,
    //                        items: vec![
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 3,
    //                                items: vec![Arg::PostponedInit(PostponedInit {
    //                                    id: 4,
    //                                    items: vec![
    //                                        Arg::PostponedInit(PostponedInit {
    //                                            id: 3,
    //                                            items: vec![Arg::PostponedInit(PostponedInit {
    //                                                id: 1,
    //                                                items: vec![Arg::String("b".to_string())],
    //                                            })],
    //                                        }),
    //                                        Arg::PostponedInit(PostponedInit {
    //                                            id: 0,
    //                                            items: vec![Arg::String("a".to_string())],
    //                                        }),
    //                                    ],
    //                                })],
    //                            }),
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 0,
    //                                items: vec![Arg::String("a".to_string())],
    //                            }),
    //                        ],
    //                    })],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 5,
    //                    items: vec![Arg::String("\0".to_string())],
    //                }),
    //            ],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "caa".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state, &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 6,
    //            items: vec![
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 3,
    //                    items: vec![Arg::PostponedInit(PostponedInit {
    //                        id: 4,
    //                        items: vec![
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 3,
    //                                items: vec![Arg::PostponedInit(PostponedInit {
    //                                    id: 4,
    //                                    items: vec![
    //                                        Arg::PostponedInit(PostponedInit {
    //                                            id: 3,
    //                                            items: vec![Arg::PostponedInit(PostponedInit {
    //                                                id: 2,
    //                                                items: vec![Arg::String("c".to_string())],
    //                                            })],
    //                                        }),
    //                                        Arg::PostponedInit(PostponedInit {
    //                                            id: 0,
    //                                            items: vec![Arg::String("a".to_string())],
    //                                        }),
    //                                    ],
    //                                })],
    //                            }),
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 0,
    //                                items: vec![Arg::String("a".to_string())],
    //                            }),
    //                        ],
    //                    })],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 5,
    //                    items: vec![Arg::String("\0".to_string())],
    //                }),
    //            ],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //}
    //
    //// @dataclass(frozen=True)
    //// class X:
    ////     x: Union[tuple[Union[X, Literal["a"]], Literal["b"]], Literal["c"]]
    ////
    ////
    //// @pytest.mark.parametrize(
    ////     "cls,string,expected",
    ////     [
    ////         (X, "c", X("c")),
    ////         (X, "cb", X((X("c"), "b"))),
    ////         (X, "cbb", X((X((X("c"), "b")), "b"))),
    ////         (X, "cbbb", X((X((X((X("c"), "b")), "b")), "b"))),
    ////         (X, "cbbbb", X((X((X((X((X("c"), "b")), "b")), "b")), "b"))),
    ////         (X, "cbbbbb", X((X((X((X((X((X("c"), "b")), "b")), "b")), "b")), "b"))),
    ////         (X, "ab", X(("a", "b"))),
    ////         (X, "abb", X((X(("a", "b")), "b"))),
    ////         (X, "abbb", X((X((X(("a", "b")), "b")), "b"))),
    ////         (X, "abbbb", X((X((X((X(("a", "b")), "b")), "b")), "b"))),
    ////         (X, "abbbbb", X((X((X((X((X(("a", "b")), "b")), "b")), "b")), "b"))),
    ////     ],
    //// )
    //// def test_recursive_nested_choice(cls, string, expected):
    ////     result = parse(cls, string)
    ////     assert result == expected
    //#[test]
    //fn test_recursive_nested_choice() {
    //    let literal1 = Literal { value: "a".to_string() };
    //    let literal2 = Literal { value: "b".to_string() };
    //    let literal3 = Literal { value: "c".to_string() };
    //    let choice1 = Choice { args: vec![4, 0] };
    //    let choice2 = Choice { args: vec![5, 2] };
    //    let sequence = Sequence { args: vec![3, 1] };
    //    let end = Literal { value: "\0".to_string() };
    //    let start = Sequence { args: vec![4, 6] };
    //
    //    let symbol_table = vec![
    //        Box::new(literal1) as Box<dyn Combinator>,
    //        Box::new(literal2) as Box<dyn Combinator>,
    //        Box::new(literal3) as Box<dyn Combinator>,
    //        Box::new(choice1) as Box<dyn Combinator>,
    //        Box::new(choice2) as Box<dyn Combinator>,
    //        Box::new(sequence) as Box<dyn Combinator>,
    //        Box::new(end) as Box<dyn Combinator>,
    //    ]
    //    .into_iter()
    //    .enumerate()
    //    .map(|(i, x)| (i as Id, x))
    //    .collect();
    //    let mut session = Session::default();
    //    let mut mutable_state = MutableState::new();
    //    let immutable_state = ImmutableState::new();
    //    let mut config = Config { symbol_table, subject: "".to_string() };
    //
    //    let string = "c".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 7,
    //            items: vec![
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 4,
    //                    items: vec![Arg::PostponedInit(PostponedInit {
    //                        id: 2,
    //                        items: vec![Arg::String("c".to_string())],
    //                    })],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 6,
    //                    items: vec![Arg::String("\0".to_string())],
    //                }),
    //            ],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "cb".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 7,
    //            items: vec![
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 4,
    //                    items: vec![Arg::PostponedInit(PostponedInit {
    //                        id: 5,
    //                        items: vec![
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 3,
    //                                items: vec![Arg::PostponedInit(PostponedInit {
    //                                    id: 4,
    //                                    items: vec![Arg::PostponedInit(PostponedInit {
    //                                        id: 2,
    //                                        items: vec![Arg::String("c".to_string())],
    //                                    })],
    //                                })],
    //                            }),
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 1,
    //                                items: vec![Arg::String("b".to_string())],
    //                            }),
    //                        ],
    //                    })],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 6,
    //                    items: vec![Arg::String("\0".to_string())],
    //                }),
    //            ],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "cbb".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 7,
    //            items: vec![
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 4,
    //                    items: vec![Arg::PostponedInit(PostponedInit {
    //                        id: 5,
    //                        items: vec![
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 3,
    //                                items: vec![Arg::PostponedInit(PostponedInit {
    //                                    id: 4,
    //                                    items: vec![Arg::PostponedInit(PostponedInit {
    //                                        id: 5,
    //                                        items: vec![
    //                                            Arg::PostponedInit(PostponedInit {
    //                                                id: 3,
    //                                                items: vec![Arg::PostponedInit(
    //                                                    PostponedInit {
    //                                                        id: 4,
    //                                                        items: vec![Arg::PostponedInit(
    //                                                            PostponedInit {
    //                                                                id: 2,
    //                                                                items: vec![Arg::String(
    //                                                                    "c".to_string()
    //                                                                )],
    //                                                            }
    //                                                        )],
    //                                                    }
    //                                                )],
    //                                            }),
    //                                            Arg::PostponedInit(PostponedInit {
    //                                                id: 1,
    //                                                items: vec![Arg::String("b".to_string())],
    //                                            }),
    //                                        ],
    //                                    })],
    //                                })],
    //                            }),
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 1,
    //                                items: vec![Arg::String("b".to_string())],
    //                            }),
    //                        ],
    //                    })],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 6,
    //                    items: vec![Arg::String("\0".to_string())],
    //                }),
    //            ],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "cbbb".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //            result.value,
    //            PostponedInit {
    //                id: 7,
    //                items: vec![
    //                    Arg::PostponedInit(PostponedInit {
    //                        id: 4,
    //                        items: vec![Arg::PostponedInit(PostponedInit {
    //                            id: 5,
    //                            items: vec![
    //                                Arg::PostponedInit(PostponedInit {
    //                                    id: 3,
    //                                    items: vec![Arg::PostponedInit(PostponedInit {
    //                                        id: 4,
    //                                        items: vec![Arg::PostponedInit(PostponedInit {
    //                                            id: 5,
    //                                            items: vec![
    //                                                Arg::PostponedInit(PostponedInit {
    //                                                    id: 3,
    //                                                    items: vec![Arg::PostponedInit(PostponedInit {
    //                                                        id: 4,
    //                                                        items: vec![Arg::PostponedInit(
    //                                                            PostponedInit {
    //                                                                id: 5,
    //                                                                items: vec![
    //                                                                    Arg::PostponedInit(
    //                                                                        PostponedInit {
    //                                                                            id: 3,
    //                                                                            items: vec![
    //                                                                                Arg::PostponedInit(
    //                                                                                    PostponedInit {
    //                                                                                        id: 4,
    //                                                                                        items: vec![
    //                                                                                            Arg::PostponedInit(
    //                                                                                                PostponedInit {
    //                                                                                                    id: 2,
    //                                                                                                    items: vec![Arg::String(
    //                                                                                                        "c".to_string()
    //                                                                                                    )],
    //                                                                                                }
    //                                                                                            )
    //                                                                                        ],
    //                                                                                    }
    //                                                                                )
    //                                                                            ],
    //                                                                        }
    //                                                                    ),
    //                                                                    Arg::PostponedInit(
    //                                                                        PostponedInit {
    //                                                                            id: 1,
    //                                                                            items: vec![Arg::String(
    //                                                                                "b".to_string()
    //                                                                            )],
    //                                                                        }
    //                                                                    ),
    //                                                                ],
    //                                                            }
    //                                                        )],
    //                                                    })],
    //                                                }),
    //                                                Arg::PostponedInit(PostponedInit {
    //                                                    id: 1,
    //                                                    items: vec![Arg::String("b".to_string())],
    //                                                }),
    //                                            ],
    //                                        })],
    //                                    })],
    //                                }),
    //                                Arg::PostponedInit(PostponedInit {
    //                                    id: 1,
    //                                    items: vec![Arg::String("b".to_string())],
    //                                }),
    //                            ],
    //                        })],
    //                    }),
    //                    Arg::PostponedInit(PostponedInit {
    //                        id: 6,
    //                        items: vec![Arg::String("\0".to_string())],
    //                    }),
    //                ],
    //            }
    //        );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "cbbbb".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //            result.value,
    //            PostponedInit {
    //                id: 7,
    //                items: vec![
    //                    Arg::PostponedInit(PostponedInit {
    //                        id: 4,
    //                        items: vec![Arg::PostponedInit(PostponedInit {
    //                            id: 5,
    //                            items: vec![
    //                                Arg::PostponedInit(PostponedInit {
    //                                    id: 3,
    //                                    items: vec![Arg::PostponedInit(PostponedInit {
    //                                        id: 4,
    //                                        items: vec![Arg::PostponedInit(PostponedInit {
    //                                            id: 5,
    //                                            items: vec![
    //                                                Arg::PostponedInit(PostponedInit {
    //                                                    id: 3,
    //                                                    items: vec![Arg::PostponedInit(PostponedInit {
    //                                                        id: 4,
    //                                                        items: vec![Arg::PostponedInit(
    //                                                            PostponedInit {
    //                                                                id: 5,
    //                                                                items: vec![
    //                                                                    Arg::PostponedInit(
    //                                                                        PostponedInit {
    //                                                                            id: 3,
    //                                                                            items: vec![
    //                                                                                Arg::PostponedInit(
    //                                                                                    PostponedInit {
    //                                                                                        id: 4,
    //                                                                                        items: vec![
    //                                                                                            Arg::PostponedInit(
    //                                                                                                PostponedInit {
    //                                                                                                    id: 5,
    //                                                                                                    items: vec![
    //                                                                                                        Arg::PostponedInit(
    //                                                                                                            PostponedInit {
    //                                                                                                                id: 3,
    //                                                                                                                items: vec![
    //                                                                                                                    Arg::PostponedInit(
    //                                                                                                                        PostponedInit {
    //                                                                                                                            id: 4,
    //                                                                                                                            items: vec![
    //                                                                                                                                Arg::PostponedInit(
    //                                                                                                                                    PostponedInit {
    //                                                                                                                                        id: 2,
    //                                                                                                                                        items: vec![Arg::String(
    //                                                                                                                                            "c".to_string()
    //                                                                                                                                        )],
    //                                                                                                                                    }
    //                                                                                                                                )
    //                                                                                                                            ],
    //                                                                                                                        }
    //                                                                                                                    )
    //                                                                                                                ],
    //                                                                                                            }
    //                                                                                                        ),
    //                                                                                                        Arg::PostponedInit(
    //                                                                                                            PostponedInit {
    //                                                                                                                id: 1,
    //                                                                                                                items: vec![Arg::String(
    //                                                                                                                    "b".to_string()
    //                                                                                                                )],
    //                                                                                                            }
    //                                                                                                        ),
    //                                                                                                    ],
    //                                                                                                }
    //                                                                                            )
    //                                                                                        ],
    //                                                                                    }
    //                                                                                )
    //                                                                            ],
    //                                                                        }
    //                                                                    ),
    //                                                                    Arg::PostponedInit(
    //                                                                        PostponedInit {
    //                                                                            id: 1,
    //                                                                            items: vec![Arg::String(
    //                                                                                "b".to_string()
    //                                                                            )],
    //                                                                        }
    //                                                                    ),
    //                                                                ],
    //                                                            }
    //                                                        )],
    //                                                    })],
    //                                                }),
    //                                                Arg::PostponedInit(PostponedInit {
    //                                                    id: 1,
    //                                                    items: vec![Arg::String("b".to_string())],
    //                                                }),
    //                                            ],
    //                                        })],
    //                                    })],
    //                                }),
    //                                Arg::PostponedInit(PostponedInit {
    //                                    id: 1,
    //                                    items: vec![Arg::String("b".to_string())],
    //                                }),
    //                            ],
    //                        })],
    //                    }),
    //                    Arg::PostponedInit(PostponedInit {
    //                        id: 6,
    //                        items: vec![Arg::String("\0".to_string())],
    //                    }),
    //                ],
    //            }
    //        );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "ab".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state, &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        //PostponedInit { id: 7, items: [PostponedInit(PostponedInit { id: 4, items: [PostponedInit(PostponedInit { id: 5, items: [PostponedInit(PostponedInit { id: 3, items: [PostponedInit(PostponedInit { id: 0, items: [String("a")] })] }), PostponedInit(PostponedInit { id: 1, items: [String("b")] })] })] }), PostponedInit(PostponedInit { id: 6, items: [String(" ")] })] }
    //        PostponedInit {
    //            id: 7,
    //            items: vec![
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 4,
    //                    items: vec![Arg::PostponedInit(PostponedInit {
    //                        id: 5,
    //                        items: vec![
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 3,
    //                                items: vec![Arg::PostponedInit(PostponedInit {
    //                                    id: 0,
    //                                    items: vec![Arg::String("a".to_string())],
    //                                })],
    //                            }),
    //                            Arg::PostponedInit(PostponedInit {
    //                                id: 1,
    //                                items: vec![Arg::String("b".to_string())],
    //                            }),
    //                        ],
    //                    })],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 6,
    //                    items: vec![Arg::String("\0".to_string())],
    //                }),
    //            ],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //}
    //
    //// @dataclass(frozen=True)
    //// class X:
    ////     x: tuple[Literal["a"], Union[tuple[Union[Literal["b"], Literal["a"]]], X]]
    ////
    ////
    //// @pytest.mark.parametrize(
    ////     "start,string",
    ////     [
    ////         (X, "aa"),
    ////         (X, "aaa"),
    ////         (X, "aaaa"),
    ////         (X, "a" * 5),
    ////         (X, "a" * 10),
    ////         (X, "a" * 20),
    ////         (X, "a" * 40),
    ////         (X, "a" * 80),
    ////     ],
    //// )
    //// def test_arithmetic_expression_does_not_fail(start, string):
    ////     parse(start, string)
    //#[test]
    //fn test_arithmetic_expression_does_not_fail() {
    //    let literal1 = Literal { value: "a".to_string() }; //0
    //    let literal2 = Literal { value: "b".to_string() }; //1
    //    let choice1 = Choice { args: vec![0] }; //2
    //                                            // let choice1 = Literal { value: "a".to_string() }; //2
    //    let choice2 = Choice { args: vec![4, 5] }; //3
    //    let sequence1 = Sequence { args: vec![2] }; //4
    //    let sequence2 = Sequence { args: vec![0, 3] }; //5
    //    let end = Literal { value: "\0".to_string() }; //6
    //    let start = Sequence { args: vec![5, 6] }; //7
    //
    //    let symbol_table = vec![
    //        Box::new(literal1) as Box<dyn Combinator>,
    //        Box::new(literal2) as Box<dyn Combinator>,
    //        Box::new(choice1) as Box<dyn Combinator>,
    //        Box::new(choice2) as Box<dyn Combinator>,
    //        Box::new(sequence1) as Box<dyn Combinator>,
    //        Box::new(sequence2) as Box<dyn Combinator>,
    //        Box::new(end) as Box<dyn Combinator>,
    //    ]
    //    .into_iter()
    //    .enumerate()
    //    .map(|(i, x)| (i as Id, x))
    //    .collect();
    //    let mut session = Session::default();
    //    let mutable_state = MutableState::new();
    //    let immutable_state = ImmutableState::new();
    //    let mut config = Config { symbol_table, subject: "".to_string() };
    //
    //    let string = "aa".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 7,
    //            items: vec![
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 5,
    //                    items: vec![
    //                        Arg::PostponedInit(PostponedInit {
    //                            id: 0,
    //                            items: vec![Arg::String("a".to_string())],
    //                        }),
    //                        Arg::PostponedInit(PostponedInit {
    //                            id: 3,
    //                            items: vec![Arg::PostponedInit(PostponedInit {
    //                                id: 4,
    //                                items: vec![Arg::PostponedInit(PostponedInit {
    //                                    id: 2,
    //                                    items: vec![Arg::PostponedInit(PostponedInit {
    //                                        id: 0,
    //                                        items: vec![Arg::String("a".to_string())],
    //                                    })],
    //                                })],
    //                            })],
    //                        }),
    //                    ],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 6,
    //                    items: vec![Arg::String("\0".to_string())],
    //                }),
    //            ],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "aaa".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    // PostponedInit { id: 7, items: [PostponedInit(PostponedInit { id: 5, items: [PostponedInit(PostponedInit { id: 0, items: [String("a")] }), PostponedInit(PostponedInit { id: 3, items: [PostponedInit(PostponedInit { id: 5, items: [PostponedInit(PostponedInit { id: 0, items: [String("a")] }), PostponedInit(PostponedInit { id: 3, items: [PostponedInit(PostponedInit { id: 4, items: [PostponedInit(PostponedInit { id: 2, items: [PostponedInit(PostponedInit { id: 0, items: [String("a")] })] })] })] })] })] })] }), PostponedInit(PostponedInit { id: 6, items: [String(" ")] })] }
    //    assert_eq!(
    //        result.value,
    //        PostponedInit {
    //            id: 7,
    //            items: vec![
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 5,
    //                    items: vec![
    //                        Arg::PostponedInit(PostponedInit {
    //                            id: 0,
    //                            items: vec![Arg::String("a".to_string())],
    //                        }),
    //                        Arg::PostponedInit(PostponedInit {
    //                            id: 3,
    //                            items: vec![Arg::PostponedInit(PostponedInit {
    //                                id: 5,
    //                                items: vec![
    //                                    Arg::PostponedInit(PostponedInit {
    //                                        id: 0,
    //                                        items: vec![Arg::String("a".to_string())],
    //                                    }),
    //                                    Arg::PostponedInit(PostponedInit {
    //                                        id: 3,
    //                                        items: vec![Arg::PostponedInit(PostponedInit {
    //                                            id: 4,
    //                                            items: vec![Arg::PostponedInit(PostponedInit {
    //                                                id: 2,
    //                                                items: vec![Arg::PostponedInit(
    //                                                    PostponedInit {
    //                                                        id: 0,
    //                                                        items: vec![Arg::String(
    //                                                            "a".to_string()
    //                                                        )],
    //                                                    }
    //                                                )],
    //                                            })],
    //                                        })],
    //                                    }),
    //                                ],
    //                            })],
    //                        }),
    //                    ],
    //                }),
    //                Arg::PostponedInit(PostponedInit {
    //                    id: 6,
    //                    items: vec![Arg::String("\0".to_string())],
    //                }),
    //            ],
    //        }
    //    );
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "aaaa".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(result.value, PostponedInit { id: 7, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] })] })] })] })] })] })] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })] });
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let string = "aaaaa".to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(&mut mutable_state.clone(), &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(result.value, PostponedInit {
    //        id: 7,
    //        items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] })] })] })] })] })] })] })] })] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })],
    //    });
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    // Now just test that parsing doesn't fail
    //    for i in [10, 20, 40, 80].iter() {
    //        let _string = "a".repeat(*i) + "\0";
    //        let result = start
    //            .parse_generator(
    //                &mut mutable_state.clone(),
    //                &immutable_state,
    //                &config,
    //                &mut session,
    //            )
    //            .unwrap();
    //        assert_eq!(
    //            result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //            "".to_string()
    //        );
    //    }
    //
    //    // Pretty print session info
    //    session.pretty_print();
    //}

    //pub fn make_json_symbol_table() -> HashMap<Id, Box<dyn Combinator>> {
    //    vec![
    //        (0, Box::new(Sequence { args: vec![1, 50] }) as Box<dyn Combinator>),
    //        (1, Box::new(Sequence { args: vec![2] }) as Box<dyn Combinator>),
    //        (2, Box::new(Choice { args: vec![3, 17] }) as Box<dyn Combinator>),
    //        (3, Box::new(Sequence { args: vec![4, 7, 48] }) as Box<dyn Combinator>),
    //        (4, Box::new(Sequence { args: vec![5, 6] }) as Box<dyn Combinator>),
    //        (5, Box::new(Regex::new(r"\s*".to_string())) as Box<dyn Combinator>),
    //        (6, Box::new(Literal { value: "{".to_string() }) as Box<dyn Combinator>),
    //        (7, Box::new(Choice { args: vec![8, 26] }) as Box<dyn Combinator>),
    //        (8, Box::new(Sequence { args: vec![9, 46] }) as Box<dyn Combinator>),
    //        (9, Box::new(Sequence { args: vec![10, 13, 15] }) as Box<dyn Combinator>),
    //        (10, Box::new(Sequence { args: vec![11] }) as Box<dyn Combinator>),
    //        (11, Box::new(Sequence { args: vec![5, 12] }) as Box<dyn Combinator>),
    //        (12, Box::new(Regex::new(r#""[^"]*""#.to_string())) as Box<dyn Combinator>),
    //        (13, Box::new(Sequence { args: vec![5, 14] }) as Box<dyn Combinator>),
    //        (14, Box::new(Literal { value: ":".to_string() }) as Box<dyn Combinator>),
    //        (15, Box::new(Sequence { args: vec![16] }) as Box<dyn Combinator>),
    //        (16, Box::new(Choice { args: vec![3, 17, 10, 29, 37, 43] }) as Box<dyn Combinator>),
    //        (17, Box::new(Sequence { args: vec![18, 20, 27] }) as Box<dyn Combinator>),
    //        (18, Box::new(Sequence { args: vec![5, 19] }) as Box<dyn Combinator>),
    //        (19, Box::new(Literal { value: "[".to_string() }) as Box<dyn Combinator>),
    //        (20, Box::new(Choice { args: vec![21, 26] }) as Box<dyn Combinator>),
    //        (21, Box::new(Sequence { args: vec![15, 22] }) as Box<dyn Combinator>),
    //        (22, Box::new(Repeat { arg: 23 }) as Box<dyn Combinator>),
    //        (23, Box::new(Sequence { args: vec![24, 15] }) as Box<dyn Combinator>),
    //        (24, Box::new(Sequence { args: vec![5, 25] }) as Box<dyn Combinator>),
    //        (25, Box::new(Literal { value: ",".to_string() }) as Box<dyn Combinator>),
    //        (26, Box::new(NoneProxy {}) as Box<dyn Combinator>),
    //        (27, Box::new(Sequence { args: vec![5, 28] }) as Box<dyn Combinator>),
    //        (28, Box::new(Literal { value: "]".to_string() }) as Box<dyn Combinator>),
    //        (29, Box::new(Sequence { args: vec![30] }) as Box<dyn Combinator>),
    //        (30, Box::new(Choice { args: vec![31, 34] }) as Box<dyn Combinator>),
    //        (31, Box::new(Sequence { args: vec![32] }) as Box<dyn Combinator>),
    //        (32, Box::new(Sequence { args: vec![5, 33] }) as Box<dyn Combinator>),
    //        (
    //            33,
    //            Box::new(Regex::new(r"-?(([1-9]\d*|0)\.\d*|(\.\d+))(e[+-]?\d+)?|inf".to_string()))
    //                as Box<dyn Combinator>,
    //        ),
    //        (34, Box::new(Sequence { args: vec![35] }) as Box<dyn Combinator>),
    //        (35, Box::new(Sequence { args: vec![5, 36] }) as Box<dyn Combinator>),
    //        (36, Box::new(Regex::new(r"-?((0|[1-9]\d*))".to_string())) as Box<dyn Combinator>),
    //        (37, Box::new(Sequence { args: vec![38] }) as Box<dyn Combinator>),
    //        (38, Box::new(Choice { args: vec![39, 41] }) as Box<dyn Combinator>),
    //        (39, Box::new(Sequence { args: vec![5, 40] }) as Box<dyn Combinator>),
    //        (40, Box::new(Literal { value: "true".to_string() }) as Box<dyn Combinator>),
    //        (41, Box::new(Sequence { args: vec![5, 42] }) as Box<dyn Combinator>),
    //        (42, Box::new(Literal { value: "false".to_string() }) as Box<dyn Combinator>),
    //        (43, Box::new(Sequence { args: vec![44] }) as Box<dyn Combinator>),
    //        (44, Box::new(Sequence { args: vec![5, 45] }) as Box<dyn Combinator>),
    //        (45, Box::new(Literal { value: "null".to_string() }) as Box<dyn Combinator>),
    //        (46, Box::new(Repeat { arg: 47 }) as Box<dyn Combinator>),
    //        (47, Box::new(Sequence { args: vec![24, 9] }) as Box<dyn Combinator>),
    //        (48, Box::new(Sequence { args: vec![5, 49] }) as Box<dyn Combinator>),
    //        (49, Box::new(Literal { value: "}".to_string() }) as Box<dyn Combinator>),
    //        (50, Box::new(Literal { value: "\0".to_string() }) as Box<dyn Combinator>),
    //    ]
    //        .into_iter()
    //        .map(|(i, x)| (i as Id, x))
    //        .collect()
    //}
    //
    //#[test_case("test/data/generated_0001.json"; "generated_0001.json")]
    //#[test_case("test/data/generated_0005.json"; "generated_0005.json")]
    //#[test_case("test/data/generated_0050.json"; "generated_0050.json")]
    //#[test_case("test/data/generated_0500.json"; "generated_0500.json")]
    //#[test_case("test/data/generated_5000.json"; "generated_5000.json")]
    //fn test_json(path: &str) {
    //    let symbol_table = make_json_symbol_table();
    //    let start = Sequence { args: vec![1, 50] };
    //    let start_id = 0;
    //    let mut mutable_state = MutableState::new();
    //    let immutable_state = ImmutableState::new();
    //    let mut config = Config { symbol_table, subject: "".to_string() };
    //    let mut session = Session::default();
    //
    //    let string = r#"{"a": 1, "b": 2}"#.to_string() + "\0";
    //    config.subject = string;
    //    let result = start
    //        .parse_generator(
    //            &mut mutable_state.clone(),
    //            &immutable_state,
    //            &config,
    //            &mut session,
    //        )
    //        .unwrap();
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    let mut session = Session::default();
    //    println!("----------------------------------------");
    //    println!("Loading JSON from {:?}", path);
    //    let mut file = File::open(path).unwrap();
    //    let mut json_string = String::new();
    //    file.read_to_string(&mut json_string).unwrap();
    //
    //    config.subject = json_string.to_string() + "\0";
    //    let result = start
    //        .parse_generator(&mut mutable_state, &immutable_state, &config, &mut session)
    //        .unwrap();
    //    assert_eq!(
    //        result.carried.string_match_state.get_leftover(config.subject.as_str()),
    //        "".to_string()
    //    );
    //
    //    session.pretty_print();
    //}
    //
    ////#[test_case("test/data/generated_0001.json"; "generated_0001.json")]
    ////#[test_case("test/data/generated_0005.json"; "generated_0005.json")]
    ////#[test_case("test/data/generated_0050.json"; "generated_0050.json")]
    ////#[test_case("test/data/generated_0500.json"; "generated_0500.json")]
    ////#[test_case("test/data/generated_5000.json"; "generated_5000.json")]
    //fn test_json_regex_tokenise_only(path: &str) {
    //    let mut file = File::open(path).unwrap();
    //    let mut json_string = String::new();
    //    file.read_to_string(&mut json_string).unwrap();
    //
    //    let token_specification = vec![
    //        ("NUMBER", r"-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?"),
    //        ("STRING", r#""(?:\\.|[^"])*""#),
    //        ("TRUE", r"true"),
    //        ("FALSE", r"false"),
    //        ("NULL", r"null"),
    //        ("LBRACE", r"{"),
    //        ("RBRACE", r"}"),
    //        ("LBRACKET", r"\["),
    //        ("RBRACKET", r"\]"),
    //        ("COMMA", r","),
    //        ("COLON", r":"),
    //        ("WHITESPACE", r"\s+"),
    //    ];
    //
    //
    //    let combined_regex = token_specification
    //        .iter()
    //        .map(|(_, regex)| format!("({regex})"))
    //        .collect::<Vec<String>>()
    //        .join("|");
    //
    //    let combined_regex = format!("^({})", combined_regex);
    //    let combined_regex = fancy_regex::Regex::new(combined_regex.as_str()).unwrap();
    //
    //
    //    let bounds: Vec<usize> = combined_regex
    //        .find_iter(json_string.as_str())
    //        .map(|m| m.unwrap().start())
    //        .collect();
    //
    //    println!("mean bounds: {}", bounds.iter().sum::<usize>() as f64 / bounds.len() as f64);
    //
    //    //let token_specification: Vec<(String, fancy_regex::Regex)> = token_specification
    //    //    .iter()
    //    //    .map(|(name, regex)| (name.to_string(), fancy_regex::Regex::new(regex).unwrap()))
    //    //    .collect();
    //    //
    //    //let get_token = |s: &str, pos: usize| -> Option<(String, usize, usize)> {
    //    //    for (tok_type, tok_regex) in &token_specification {
    //    //        if let Ok(Some(mat)) = tok_regex.find(&s[pos..]) {
    //    //            return Some((tok_type.to_string(), mat.start(), mat.end()));
    //    //        }
    //    //    }
    //    //    None
    //    //};
    //    //
    //    //let mut pos = 0;
    //    //let endpos = json_string.len();
    //    //
    //    //while pos < endpos {
    //    //    let (tok_type, start, end) = get_token(json_string.as_str(), pos).unwrap();
    //    //    //let tok_value = &json_string[start..end];
    //    //    pos += end;
    //    //}
    //    //
    //    //assert_eq!(pos, endpos);
    //
    //}
}
