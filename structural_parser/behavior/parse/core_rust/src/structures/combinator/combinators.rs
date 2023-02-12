use pyo3::prelude::*;

use crate::base_traits::{Combinator, Id};
use crate::combinator::backtrack::{
    persist_until_all_satisfied, recurse_with_initial_value, recurse_without_initial_value,
};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::{Arg, PostponedInit};
use crate::other::session::Session;
use crate::other::state::{ImmutableState, MutableState, ParseArgs};

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Choice {
    pub args: Vec<Id>,
}

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Sequence {
    pub args: Vec<Id>,
}

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct Repeat {
    pub arg: Id,
}

#[pymethods]
impl Choice {
    #[new]
    pub fn new(args: Vec<Id>) -> Self {
        Choice { args }
    }
}

#[pymethods]
impl Sequence {
    #[new]
    pub fn new(args: Vec<Id>) -> Self {
        Sequence { args }
    }
}

#[pymethods]
impl Repeat {
    #[new]
    pub fn new(arg: Id) -> Self {
        Repeat { arg }
    }
}

impl Combinator for Sequence {
    fn parse_generator(
        &self,
        id: Id,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult, String> {
        session.register_hit("Call: Sequence::parse_generator");

        fn state_step(
            _id: Id,
            _mutable_state: &mut MutableState,
            immutable_state: &ImmutableState,
            result: &ParseResult,
        ) -> ImmutableState {
            let mut immutable_state = immutable_state.clone();
            if result.carried.string_match_state != immutable_state.carried.string_match_state {
                // The input has advanced, so we relax the left-recursion avoidance stuff.
                immutable_state.skip = vec![];
                immutable_state.left_inject = None;
            }
            immutable_state.carried = result.carried.clone();
            immutable_state
        }

        fn combine_result_values(id: Id, result_values: Vec<PostponedInit>) -> PostponedInit {
            PostponedInit {
                id,
                items: result_values.into_iter().map(Arg::PostponedInit).collect(),
            }
        }

        persist_until_all_satisfied(
            id,
            &self.args,
            mutable_state,
            immutable_state,
            config,
            session,
            state_step,
            combine_result_values,
        )
    }
}

impl Combinator for Repeat {
    fn parse_generator(
        &self,
        id: Id,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult, String> {
        session.register_hit("Call: Repeat::parse_generator");

        fn state_step(
            _id: Id,
            _mutable_state: &mut MutableState,
            immutable_state: &ImmutableState,
            result: &ParseResult,
        ) -> ImmutableState {
            let mut immutable_state = immutable_state.clone();
            immutable_state.carried = result.carried.clone();
            immutable_state
        }

        fn combine_result_values(id: Id, result_values: Vec<PostponedInit>) -> PostponedInit {
            PostponedInit {
                id,
                items: result_values.into_iter().map(Arg::PostponedInit).collect(),
            }
        }

        fn parse_inner(
            to: &Repeat,
            mutable_state: &mut MutableState,
            immutable_state: &ImmutableState,
            config: &Config,
            session: &mut Session,
        ) -> Result<ParseResult, String> {
            // Parse with the inner combinator
            config.symbol_table.get(&to.arg).unwrap().parse_generator(
                to.arg,
                mutable_state,
                immutable_state,
                config,
                session,
            )
        }

        recurse_with_initial_value(
            self,
            id,
            mutable_state,
            immutable_state,
            config,
            session,
            parse_inner,
            state_step,
            combine_result_values,
            true,
        )
    }
}

impl Combinator for Choice {
    fn parse_generator(
        &self,
        id: Id,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult, String> {
        session.register_hit("Call: Choice::parse_generator");

        // Left-inject
        if let Some((
                        ParseArgs {
                            value: left_inject_string_state,
                            to: left_inject_id,
                        },
                        left_inject_result,
                    )) = &immutable_state.left_inject
        {
            if *left_inject_string_state == immutable_state.carried.string_match_state
                && *left_inject_id == id
            {
                session.register_hit("Left-inject");
                let mut left_inject_result = left_inject_result.clone();
                left_inject_result.carried.flow = immutable_state.carried.flow.clone();
                left_inject_result.value = PostponedInit {
                    id,
                    items: vec![Arg::PostponedInit(left_inject_result.value)],
                };
                return Ok(left_inject_result);
            }
        }

        // Skip
        if immutable_state.skip.contains(&ParseArgs {
            value: immutable_state.carried.string_match_state.clone(),
            to: id,
        }) {
            session.register_hit("Skip");
            return Err("Mismatch".to_string());
        }

        let mut immutable_state = immutable_state.clone();

        immutable_state.skip.push(ParseArgs {
            value: immutable_state.carried.string_match_state.clone(),
            to: id,
        });

        fn state_step(
            id: Id,
            _mutable_state: &mut MutableState,
            immutable_state: &ImmutableState,
            result: &ParseResult,
        ) -> ImmutableState {
            let mut immutable_state = immutable_state.clone();
            immutable_state.left_inject = Option::from((
                ParseArgs {
                    value: immutable_state.carried.string_match_state.clone(),
                    to: id,
                },
                result.clone(),
            ));
            immutable_state.carried.flow = result.carried.flow.clone();
            immutable_state
        }

        fn combine_result_values(id: Id, result_values: Vec<PostponedInit>) -> PostponedInit {
            let final_result = result_values.into_iter().last().unwrap();
            PostponedInit {
                id,
                items: vec![Arg::PostponedInit(final_result)],
            }
        }

        fn make_choice(
            to: &Choice,
            mutable_state: &mut MutableState,
            immutable_state: &ImmutableState,
            config: &Config,
            session: &mut Session,
        ) -> Result<ParseResult, String> {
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

            immutable_state.carried.flow.alloc(
                &mut mutable_state.flow,
                get_most_significant_bit(to.args.len()),
            );

            let tos_ids = to.args.clone();
            let tos = tos_ids
                .iter()
                .map(|x| config.symbol_table.get(x).unwrap())
                .collect::<Vec<&Box<dyn Combinator>>>();
            loop {
                let i = immutable_state
                    .carried
                    .flow
                    .get(&mut mutable_state.flow, immutable_state.carried.flow.cursor);

                if i >= tos.len() {
                    assert!(!immutable_state.carried.flow.backtracking());
                    return Err("Backtrack".to_string());
                }

                let result = tos[i].parse_generator(
                    tos_ids[i],
                    mutable_state,
                    &immutable_state,
                    config,
                    session,
                );

                if result.is_ok() {
                    session.register_hit("Choice::make_choice: Success");
                    return result;
                }

                if i + 1 == tos.len() {
                    return result;
                }

                let cursor = immutable_state.carried.flow.cursor;
                immutable_state.carried.flow = immutable_state
                    .carried
                    .flow
                    .forget_subsequent(&mut mutable_state.flow, cursor)
                    .increment(&mut mutable_state.flow, cursor);
                session.register_hit("Choice::make_choice: Backtrack");
            }
        }

        recurse_without_initial_value(
            self,
            id,
            mutable_state,
            &immutable_state,
            config,
            session,
            make_choice,
            state_step,
            combine_result_values,
            false,
        )
    }
}

#[cfg(test)]
mod tests {
    use std::collections::HashMap;
    use std::fs::File;
    use std::io::Read;

    use test_case::test_case;

    use crate::base_traits::{Combinator, Id};
    use crate::other::config::Config;
    use crate::other::postponed_init::{Arg, PostponedInit};
    use crate::other::session::Session;
    use crate::other::state::{ImmutableState, MutableState};
    use crate::terminal::terminals::{Literal, NoneProxy, Regex};

    use super::*;

    #[test]
    fn test_sequence() {
        let literal1 = Literal {
            value: "abc".to_string(),
        };
        let literal2 = Literal {
            value: "def".to_string(),
        };
        let sequence = Sequence { args: vec![0, 1] };
        let symbol_table = vec![literal1, literal2]
            .into_iter()
            .enumerate()
            .map(|(i, x)| (i as Id, Box::new(x) as Box<dyn Combinator>))
            .collect();
        let mut session = Session::default();
        let mut mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();
        let string = "abcdef".to_string();
        let config = Config {
            symbol_table,
            string,
        };
        let result = sequence
            .parse_generator(
                2,
                &mut mutable_state,
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 2,
                items: vec![
                    Arg::PostponedInit(PostponedInit {
                        id: 0,
                        items: vec![Arg::String("abc".to_string())],
                    }),
                    Arg::PostponedInit(PostponedInit {
                        id: 1,
                        items: vec![Arg::String("def".to_string())],
                    }),
                ],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        session.pretty_print();
    }

    #[test]
    fn test_choice() {
        let literal1 = Literal {
            value: "abc".to_string(),
        };
        let literal2 = Literal {
            value: "def".to_string(),
        };
        let choice = Choice { args: vec![0, 1] };
        let symbol_table: HashMap<Id, Box<dyn Combinator>> = vec![literal1, literal2]
            .into_iter()
            .enumerate()
            .map(|(i, x)| (i as Id, Box::new(x) as Box<dyn Combinator>))
            .collect();
        let mut session = Session::default();
        let mut mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();
        let string = "abcdef".to_string();
        let mut config = Config {
            symbol_table,
            string,
        };

        let result = choice
            .parse_generator(
                2,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 2,
                items: vec![Arg::PostponedInit(PostponedInit {
                    id: 0,
                    items: vec![Arg::String("abc".to_string())],
                })],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "def".to_string()
        );

        let string = "def".to_string();
        config.string = string;
        let result = choice
            .parse_generator(
                2,
                &mut mutable_state,
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 2,
                items: vec![Arg::PostponedInit(PostponedInit {
                    id: 1,
                    items: vec![Arg::String("def".to_string())],
                })],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );
    }

    #[test]
    fn test_repeat() {
        let literal1 = Literal {
            value: "abc".to_string(),
        };
        let repeat = Repeat { arg: 0 };
        let symbol_table = vec![literal1]
            .into_iter()
            .enumerate()
            .map(|(i, x)| (i as Id, Box::new(x) as Box<dyn Combinator>))
            .collect();
        let mut session = Session::default();
        let mut mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();
        let mut config = Config {
            symbol_table,
            string: "".to_string(),
        };

        // let string = "";
        // let result = repeat
        //     .parse_generator(1, &mut mutable_state.clone(), &immutable_state,&config, &mut session)
        //     .unwrap();
        // assert_eq!(
        //     result.value,
        //     PostponedInit {
        //         id: 1,
        //         items: vec![],
        //     }
        // );
        // assert_eq!(
        //     result
        //         .carried
        //         .string_match_state
        //         .get_leftover(config.string.as_str()),
        //     "".to_string()
        // );

        let string = "abc";
        config.string = string.to_string();
        let result = repeat
            .parse_generator(
                1,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 1,
                items: vec![Arg::PostponedInit(PostponedInit {
                    id: 0,
                    items: vec![Arg::String("abc".to_string())],
                })],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        let string = "abcabc";
        config.string = string.to_string();
        let result = repeat
            .parse_generator(
                1,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 1,
                items: vec![
                    Arg::PostponedInit(PostponedInit {
                        id: 0,
                        items: vec![Arg::String("abc".to_string())],
                    }),
                    Arg::PostponedInit(PostponedInit {
                        id: 0,
                        items: vec![Arg::String("abc".to_string())],
                    }),
                ],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        let string = "abcabcabc";
        config.string = string.to_string();
        let result = repeat
            .parse_generator(
                1,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 1,
                items: vec![
                    Arg::PostponedInit(PostponedInit {
                        id: 0,
                        items: vec![Arg::String("abc".to_string())],
                    }),
                    Arg::PostponedInit(PostponedInit {
                        id: 0,
                        items: vec![Arg::String("abc".to_string())],
                    }),
                    Arg::PostponedInit(PostponedInit {
                        id: 0,
                        items: vec![Arg::String("abc".to_string())],
                    }),
                ],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        let string = "def";
        config.string = string.to_string();
        let result = repeat
            .parse_generator(
                1,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 1,
                items: vec![],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "def".to_string()
        );

        let string = "abcdef";
        config.string = string.to_string();
        let result = repeat
            .parse_generator(
                1,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 1,
                items: vec![Arg::PostponedInit(PostponedInit {
                    id: 0,
                    items: vec![Arg::String("abc".to_string())],
                })],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "def".to_string()
        );

        let string = "abcab";
        config.string = string.to_string();
        let result = repeat
            .parse_generator(
                1,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 1,
                items: vec![Arg::PostponedInit(PostponedInit {
                    id: 0,
                    items: vec![Arg::String("abc".to_string())],
                })],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "ab".to_string()
        );

        for i in 0..5 {
            let string = "abc".repeat(i) + "ab";
            config.string = string.to_string();
            let result = repeat
                .parse_generator(
                    1,
                    &mut mutable_state.clone(),
                    &immutable_state,
                    &config,
                    &mut session,
                )
                .unwrap();
            assert_eq!(
                result.value,
                PostponedInit {
                    id: 1,
                    items: vec![
                        Arg::PostponedInit(PostponedInit {
                            id: 0,
                            items: vec![Arg::String("abc".to_string())],
                        });
                        i
                    ],
                }
            );
            assert_eq!(
                result
                    .carried
                    .string_match_state
                    .get_leftover(config.string.as_str()),
                "ab".to_string()
            );
        }
    }

    #[test]
    fn test_recursive_b_ba_baa_baaa_etc() {
        let literal1 = Literal {
            value: "a".to_string(),
        };
        let literal2 = Literal {
            value: "b".to_string(),
        };
        let choice = Choice { args: vec![3, 1] };
        let sequence = Sequence { args: vec![4, 0] };
        let class = Sequence { args: vec![2] };
        let end = Literal {
            value: "\0".to_string(),
        };
        let start = Sequence { args: vec![4, 5] };

        let symbol_table = vec![
            Box::new(literal1) as Box<dyn Combinator>,
            Box::new(literal2) as Box<dyn Combinator>,
            Box::new(choice) as Box<dyn Combinator>,
            Box::new(sequence) as Box<dyn Combinator>,
            Box::new(class) as Box<dyn Combinator>,
            Box::new(end) as Box<dyn Combinator>,
        ]
            .into_iter()
            .enumerate()
            .map(|(i, x)| (i as Id, x))
            .collect();
        let mut session = Session::default();
        let mut mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();
        let mut config = Config {
            symbol_table,
            string: "".to_string(),
        };

        for i in 0..10 {
            let string = "b".to_string() + &"a".repeat(i) + "\0";
            config.string = string.to_string();
            let result = start
                .parse_generator(
                    7,
                    &mut mutable_state.clone(),
                    &immutable_state,
                    &config,
                    &mut session,
                )
                .unwrap();

            fn construct_expected_without_end(i: usize) -> PostponedInit {
                if i == 0 {
                    PostponedInit {
                        id: 4,
                        items: vec![Arg::PostponedInit(PostponedInit {
                            id: 2,
                            items: vec![Arg::PostponedInit(PostponedInit {
                                id: 1,
                                items: vec![Arg::String("b".to_string())],
                            })],
                        })],
                    }
                } else {
                    PostponedInit {
                        id: 4,
                        items: vec![Arg::PostponedInit(PostponedInit {
                            id: 2,
                            items: vec![Arg::PostponedInit(PostponedInit {
                                id: 3,
                                items: vec![
                                    Arg::PostponedInit(construct_expected_without_end(i - 1)),
                                    Arg::PostponedInit(PostponedInit {
                                        id: 0,
                                        items: vec![Arg::String("a".to_string())],
                                    }),
                                ],
                            })],
                        })],
                    }
                }
            }

            fn construct_expected(i: usize) -> PostponedInit {
                PostponedInit {
                    id: 7,
                    items: vec![
                        Arg::PostponedInit(construct_expected_without_end(i)),
                        Arg::PostponedInit(PostponedInit {
                            id: 5,
                            items: vec![Arg::String("\0".to_string())],
                        }),
                    ],
                }
            }

            assert_eq!(result.value, construct_expected(i));
            assert_eq!(
                result
                    .carried
                    .string_match_state
                    .get_leftover(config.string.as_str()),
                "".to_string()
            );
        }

        session.pretty_print();
    }

    // def test_recursive_c_ca_cb_caa_cab_cba_cbb_etc():
    //     @dataclass(frozen=True)
    //     class X:
    //         x: Union[tuple[X, Literal["a"]], tuple[X, Literal["b"]], Literal["c"]]
    //
    //         def __post_init__(self):
    //             # Some extra validation to make sure the class is being initialized correctly
    //             assert isinstance(self.x, tuple) and isinstance(self.x[0], X) and self.x[1] in ("a", "b") or self.x == "c"
    //
    //     execute_test_case(TestCase(cls=X, string="c", expected=X(x="c")))
    //     execute_test_case(TestCase(cls=X, string="ca", expected=X(x=(X(x="c"), "a"))))
    //     execute_test_case(TestCase(cls=X, string="cb", expected=X(x=(X(x="c"), "b"))))
    //     execute_test_case(TestCase(cls=X, string="caa", expected=X(x=(X(x=(X(x="c"), "a")), "a"))))
    //     execute_test_case(TestCase(cls=X, string="cab", expected=X(x=(X(x=(X(x="c"), "a")), "b"))))
    //     execute_test_case(TestCase(cls=X, string="cba", expected=X(x=(X(x=(X(x="c"), "b")), "a"))))
    //     execute_test_case(TestCase(cls=X, string="cbb", expected=X(x=(X(x=(X(x="c"), "b")), "b"))))
    //     execute_test_case(TestCase(cls=X, string="caaa", expected=X(x=(X(x=(X(x=(X(x="c"), "a")), "a")), "a"))))

    #[test]
    fn test_recursive_c_ca_cb_caa_cab_cba_cbb_etc() {
        let literal1 = Literal {
            value: "a".to_string(),
        };
        let literal2 = Literal {
            value: "b".to_string(),
        };
        let literal3 = Literal {
            value: "c".to_string(),
        };
        let choice = Choice {
            args: vec![4, 5, 2],
        };
        let sequence1 = Sequence { args: vec![3, 0] };
        let sequence2 = Sequence { args: vec![3, 1] };
        let end = Literal {
            value: "\0".to_string(),
        };
        let start = Sequence { args: vec![3, 6] };

        let symbol_table = vec![
            Box::new(literal1) as Box<dyn Combinator>,
            Box::new(literal2) as Box<dyn Combinator>,
            Box::new(literal3) as Box<dyn Combinator>,
            Box::new(choice) as Box<dyn Combinator>,
            Box::new(sequence1) as Box<dyn Combinator>,
            Box::new(sequence2) as Box<dyn Combinator>,
            Box::new(end) as Box<dyn Combinator>,
        ]
            .into_iter()
            .enumerate()
            .map(|(i, x)| (i as Id, x))
            .collect();
        let mut session = Session::default();
        let mut mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();
        let mut config = Config {
            symbol_table,
            string: "".to_string(),
        };

        for i in 0..5 {
            let string = "c".to_string() + &"a".repeat(i) + "\0";
            config.string = string.to_string();
            let result = start
                .parse_generator(
                    7,
                    &mut mutable_state.clone(),
                    &immutable_state,
                    &config,
                    &mut session,
                )
                .unwrap();

            fn construct_expected_without_end(i: usize) -> PostponedInit {
                if i == 0 {
                    PostponedInit {
                        id: 3,
                        items: vec![Arg::PostponedInit(PostponedInit {
                            id: 2,
                            items: vec![Arg::String("c".to_string())],
                        })],
                    }
                } else {
                    PostponedInit {
                        id: 3,
                        items: vec![Arg::PostponedInit(PostponedInit {
                            id: 4,
                            items: vec![
                                Arg::PostponedInit(construct_expected_without_end(i - 1)),
                                Arg::PostponedInit(PostponedInit {
                                    id: 0,
                                    items: vec![Arg::String("a".to_string())],
                                }),
                            ],
                        })],
                    }
                }
            }

            fn construct_expected(i: usize) -> PostponedInit {
                PostponedInit {
                    id: 7,
                    items: vec![
                        Arg::PostponedInit(construct_expected_without_end(i)),
                        Arg::PostponedInit(PostponedInit {
                            id: 6,
                            items: vec![Arg::String("\0".to_string())],
                        }),
                    ],
                }
            }

            assert_eq!(result.value, construct_expected(i));
            assert_eq!(
                result
                    .carried
                    .string_match_state
                    .get_leftover(config.string.as_str()),
                "".to_string()
            );
        }
    }

    // def test_recursive_double_backtracking():
    //     @dataclass(frozen=True)
    //     class X:
    //         x: Union[tuple[X, Literal["a"]], Literal["b"], Literal["c"]]
    //
    //     execute_test_case(TestCase(cls=X, string="b", expected=X(x="b")))
    //     execute_test_case(TestCase(cls=X, string="c", expected=X(x="c")))
    //     execute_test_case(TestCase(cls=X, string="ba", expected=X(x=(X(x="b"), "a"))))
    //     execute_test_case(TestCase(cls=X, string="ca", expected=X(x=(X(x="c"), "a"))))
    //     execute_test_case(TestCase(cls=X, string="baa", expected=X(x=(X(x=(X(x="b"), "a")), "a"))))
    //     execute_test_case(TestCase(cls=X, string="caa", expected=X(x=(X(x=(X(x="c"), "a")), "a"))))

    #[test]
    fn test_recursive_double_backtracking() {
        let literal1 = Literal {
            value: "a".to_string(),
        };
        let literal2 = Literal {
            value: "b".to_string(),
        };
        let literal3 = Literal {
            value: "c".to_string(),
        };
        let choice = Choice {
            args: vec![4, 1, 2],
        };
        let sequence1 = Sequence { args: vec![3, 0] };
        let end = Literal {
            value: "\0".to_string(),
        };
        let start = Sequence { args: vec![3, 5] };

        let symbol_table = vec![
            Box::new(literal1) as Box<dyn Combinator>,
            Box::new(literal2) as Box<dyn Combinator>,
            Box::new(literal3) as Box<dyn Combinator>,
            Box::new(choice) as Box<dyn Combinator>,
            Box::new(sequence1) as Box<dyn Combinator>,
            Box::new(end) as Box<dyn Combinator>,
        ]
            .into_iter()
            .enumerate()
            .map(|(i, x)| (i as Id, x))
            .collect();
        let mut session = Session::default();
        let mut mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();
        let mut config = Config {
            symbol_table,
            string: "".to_string(),
        };

        let string = "b".to_string() + "\0";
        config.string = string;
        let result = start
            .parse_generator(
                6,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 6,
                items: vec![
                    Arg::PostponedInit(PostponedInit {
                        id: 3,
                        items: vec![Arg::PostponedInit(PostponedInit {
                            id: 1,
                            items: vec![Arg::String("b".to_string())],
                        })],
                    }),
                    Arg::PostponedInit(PostponedInit {
                        id: 5,
                        items: vec![Arg::String("\0".to_string())],
                    }),
                ],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        let string = "c".to_string() + "\0";
        config.string = string;
        let result = start
            .parse_generator(
                6,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 6,
                items: vec![
                    Arg::PostponedInit(PostponedInit {
                        id: 3,
                        items: vec![Arg::PostponedInit(PostponedInit {
                            id: 2,
                            items: vec![Arg::String("c".to_string())],
                        })],
                    }),
                    Arg::PostponedInit(PostponedInit {
                        id: 5,
                        items: vec![Arg::String("\0".to_string())],
                    }),
                ],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        let string = "ba".to_string() + "\0";
        config.string = string;
        let result = start
            .parse_generator(
                6,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 6,
                items: vec![
                    Arg::PostponedInit(PostponedInit {
                        id: 3,
                        items: vec![Arg::PostponedInit(PostponedInit {
                            id: 4,
                            items: vec![
                                Arg::PostponedInit(PostponedInit {
                                    id: 3,
                                    items: vec![Arg::PostponedInit(PostponedInit {
                                        id: 1,
                                        items: vec![Arg::String("b".to_string())],
                                    })],
                                }),
                                Arg::PostponedInit(PostponedInit {
                                    id: 0,
                                    items: vec![Arg::String("a".to_string())],
                                }),
                            ],
                        })],
                    }),
                    Arg::PostponedInit(PostponedInit {
                        id: 5,
                        items: vec![Arg::String("\0".to_string())],
                    }),
                ],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        let string = "ca".to_string() + "\0";
        config.string = string;
        let result = start
            .parse_generator(
                6,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 6,
                items: vec![
                    Arg::PostponedInit(PostponedInit {
                        id: 3,
                        items: vec![Arg::PostponedInit(PostponedInit {
                            id: 4,
                            items: vec![
                                Arg::PostponedInit(PostponedInit {
                                    id: 3,
                                    items: vec![Arg::PostponedInit(PostponedInit {
                                        id: 2,
                                        items: vec![Arg::String("c".to_string())],
                                    })],
                                }),
                                Arg::PostponedInit(PostponedInit {
                                    id: 0,
                                    items: vec![Arg::String("a".to_string())],
                                }),
                            ],
                        })],
                    }),
                    Arg::PostponedInit(PostponedInit {
                        id: 5,
                        items: vec![Arg::String("\0".to_string())],
                    }),
                ],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        let string = "baa".to_string() + "\0";
        config.string = string;
        let result = start
            .parse_generator(
                6,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 6,
                items: vec![
                    Arg::PostponedInit(PostponedInit {
                        id: 3,
                        items: vec![Arg::PostponedInit(PostponedInit {
                            id: 4,
                            items: vec![
                                Arg::PostponedInit(PostponedInit {
                                    id: 3,
                                    items: vec![Arg::PostponedInit(PostponedInit {
                                        id: 4,
                                        items: vec![
                                            Arg::PostponedInit(PostponedInit {
                                                id: 3,
                                                items: vec![Arg::PostponedInit(PostponedInit {
                                                    id: 1,
                                                    items: vec![Arg::String("b".to_string())],
                                                })],
                                            }),
                                            Arg::PostponedInit(PostponedInit {
                                                id: 0,
                                                items: vec![Arg::String("a".to_string())],
                                            }),
                                        ],
                                    })],
                                }),
                                Arg::PostponedInit(PostponedInit {
                                    id: 0,
                                    items: vec![Arg::String("a".to_string())],
                                }),
                            ],
                        })],
                    }),
                    Arg::PostponedInit(PostponedInit {
                        id: 5,
                        items: vec![Arg::String("\0".to_string())],
                    }),
                ],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        let string = "caa".to_string() + "\0";
        config.string = string;
        let result = start
            .parse_generator(
                6,
                &mut mutable_state,
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 6,
                items: vec![
                    Arg::PostponedInit(PostponedInit {
                        id: 3,
                        items: vec![Arg::PostponedInit(PostponedInit {
                            id: 4,
                            items: vec![
                                Arg::PostponedInit(PostponedInit {
                                    id: 3,
                                    items: vec![Arg::PostponedInit(PostponedInit {
                                        id: 4,
                                        items: vec![
                                            Arg::PostponedInit(PostponedInit {
                                                id: 3,
                                                items: vec![Arg::PostponedInit(PostponedInit {
                                                    id: 2,
                                                    items: vec![Arg::String("c".to_string())],
                                                })],
                                            }),
                                            Arg::PostponedInit(PostponedInit {
                                                id: 0,
                                                items: vec![Arg::String("a".to_string())],
                                            }),
                                        ],
                                    })],
                                }),
                                Arg::PostponedInit(PostponedInit {
                                    id: 0,
                                    items: vec![Arg::String("a".to_string())],
                                }),
                            ],
                        })],
                    }),
                    Arg::PostponedInit(PostponedInit {
                        id: 5,
                        items: vec![Arg::String("\0".to_string())],
                    }),
                ],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );
    }

        // @dataclass(frozen=True)
    // class X:
    //     x: Union[tuple[Union[X, Literal["a"]], Literal["b"]], Literal["c"]]
    //
    //
    // @pytest.mark.parametrize(
    //     "cls,string,expected",
    //     [
    //         (X, "c", X("c")),
    //         (X, "cb", X((X("c"), "b"))),
    //         (X, "cbb", X((X((X("c"), "b")), "b"))),
    //         (X, "cbbb", X((X((X((X("c"), "b")), "b")), "b"))),
    //         (X, "cbbbb", X((X((X((X((X("c"), "b")), "b")), "b")), "b"))),
    //         (X, "cbbbbb", X((X((X((X((X((X("c"), "b")), "b")), "b")), "b")), "b"))),
    //         (X, "ab", X(("a", "b"))),
    //         (X, "abb", X((X(("a", "b")), "b"))),
    //         (X, "abbb", X((X((X(("a", "b")), "b")), "b"))),
    //         (X, "abbbb", X((X((X((X(("a", "b")), "b")), "b")), "b"))),
    //         (X, "abbbbb", X((X((X((X((X(("a", "b")), "b")), "b")), "b")), "b"))),
    //     ],
    // )
    // def test_recursive_nested_choice(cls, string, expected):
    //     result = parse(cls, string)
    //     assert result == expected
    #[test]
    fn test_recursive_nested_choice() {
            let literal1 = Literal {
                value: "a".to_string(),
            };
            let literal2 = Literal {
                value: "b".to_string(),
            };
            let literal3 = Literal {
                value: "c".to_string(),
            };
            let choice1 = Choice { args: vec![4, 0] };
            let choice2 = Choice { args: vec![5, 2] };
            let sequence = Sequence { args: vec![3, 1] };
            let end = Literal {
                value: "\0".to_string(),
            };
            let start = Sequence { args: vec![4, 6] };

            let symbol_table = vec![
                Box::new(literal1) as Box<dyn Combinator>,
                Box::new(literal2) as Box<dyn Combinator>,
                Box::new(literal3) as Box<dyn Combinator>,
                Box::new(choice1) as Box<dyn Combinator>,
                Box::new(choice2) as Box<dyn Combinator>,
                Box::new(sequence) as Box<dyn Combinator>,
                Box::new(end) as Box<dyn Combinator>,
            ]
                .into_iter()
                .enumerate()
                .map(|(i, x)| (i as Id, x))
                .collect();
            let mut session = Session::default();
            let mut mutable_state = MutableState::new();
            let immutable_state = ImmutableState::new();
            let mut config = Config {
                symbol_table,
                string: "".to_string(),
            };

            let string = "c".to_string() + "\0";
            config.string = string;
            let result = start
                .parse_generator(
                    7,
                    &mut mutable_state.clone(),
                    &immutable_state,
                    &config,
                    &mut session,
                )
                .unwrap();
            assert_eq!(
                result.value,
                PostponedInit {
                    id: 7,
                    items: vec![
                        Arg::PostponedInit(PostponedInit {
                            id: 4,
                            items: vec![Arg::PostponedInit(PostponedInit {
                                id: 2,
                                items: vec![Arg::String("c".to_string())],
                            })],
                        }),
                        Arg::PostponedInit(PostponedInit {
                            id: 6,
                            items: vec![Arg::String("\0".to_string())],
                        }),
                    ],
                }
            );
            assert_eq!(
                result
                    .carried
                    .string_match_state
                    .get_leftover(config.string.as_str()),
                "".to_string()
            );

            let string = "cb".to_string() + "\0";
            config.string = string;
            let result = start
                .parse_generator(
                    7,
                    &mut mutable_state.clone(),
                    &immutable_state,
                    &config,
                    &mut session,
                )
                .unwrap();
            assert_eq!(
                result.value,
                PostponedInit {
                    id: 7,
                    items: vec![
                        Arg::PostponedInit(PostponedInit {
                            id: 4,
                            items: vec![Arg::PostponedInit(PostponedInit {
                                id: 5,
                                items: vec![
                                    Arg::PostponedInit(PostponedInit {
                                        id: 3,
                                        items: vec![Arg::PostponedInit(PostponedInit {
                                            id: 4,
                                            items: vec![Arg::PostponedInit(PostponedInit {
                                                id: 2,
                                                items: vec![Arg::String("c".to_string())],
                                            })],
                                        })],
                                    }),
                                    Arg::PostponedInit(PostponedInit {
                                        id: 1,
                                        items: vec![Arg::String("b".to_string())],
                                    }),
                                ],
                            })],
                        }),
                        Arg::PostponedInit(PostponedInit {
                            id: 6,
                            items: vec![Arg::String("\0".to_string())],
                        }),
                    ],
                }
            );
            assert_eq!(
                result
                    .carried
                    .string_match_state
                    .get_leftover(config.string.as_str()),
                "".to_string()
            );

            let string = "cbb".to_string() + "\0";
            config.string = string;
            let result = start
                .parse_generator(
                    7,
                    &mut mutable_state.clone(),
                    &immutable_state,
                    &config,
                    &mut session,
                )
                .unwrap();
            assert_eq!(
                result.value,
                PostponedInit {
                    id: 7,
                    items: vec![
                        Arg::PostponedInit(PostponedInit {
                            id: 4,
                            items: vec![Arg::PostponedInit(PostponedInit {
                                id: 5,
                                items: vec![
                                    Arg::PostponedInit(PostponedInit {
                                        id: 3,
                                        items: vec![Arg::PostponedInit(PostponedInit {
                                            id: 4,
                                            items: vec![Arg::PostponedInit(PostponedInit {
                                                id: 5,
                                                items: vec![
                                                    Arg::PostponedInit(PostponedInit {
                                                        id: 3,
                                                        items: vec![Arg::PostponedInit(PostponedInit {
                                                            id: 4,
                                                            items: vec![Arg::PostponedInit(
                                                                PostponedInit {
                                                                    id: 2,
                                                                    items: vec![Arg::String(
                                                                        "c".to_string()
                                                                    )],
                                                                }
                                                            )],
                                                        })],
                                                    }),
                                                    Arg::PostponedInit(PostponedInit {
                                                        id: 1,
                                                        items: vec![Arg::String("b".to_string())],
                                                    }),
                                                ],
                                            })],
                                        })],
                                    }),
                                    Arg::PostponedInit(PostponedInit {
                                        id: 1,
                                        items: vec![Arg::String("b".to_string())],
                                    }),
                                ],
                            })],
                        }),
                        Arg::PostponedInit(PostponedInit {
                            id: 6,
                            items: vec![Arg::String("\0".to_string())],
                        }),
                    ],
                }
            );
            assert_eq!(
                result
                    .carried
                    .string_match_state
                    .get_leftover(config.string.as_str()),
                "".to_string()
            );

            let string = "cbbb".to_string() + "\0";
            config.string = string;
            let result = start
                .parse_generator(
                    7,
                    &mut mutable_state.clone(),
                    &immutable_state,
                    &config,
                    &mut session,
                )
                .unwrap();
            assert_eq!(
                result.value,
                PostponedInit {
                    id: 7,
                    items: vec![
                        Arg::PostponedInit(PostponedInit {
                            id: 4,
                            items: vec![Arg::PostponedInit(PostponedInit {
                                id: 5,
                                items: vec![
                                    Arg::PostponedInit(PostponedInit {
                                        id: 3,
                                        items: vec![Arg::PostponedInit(PostponedInit {
                                            id: 4,
                                            items: vec![Arg::PostponedInit(PostponedInit {
                                                id: 5,
                                                items: vec![
                                                    Arg::PostponedInit(PostponedInit {
                                                        id: 3,
                                                        items: vec![Arg::PostponedInit(PostponedInit {
                                                            id: 4,
                                                            items: vec![Arg::PostponedInit(
                                                                PostponedInit {
                                                                    id: 5,
                                                                    items: vec![
                                                                        Arg::PostponedInit(
                                                                            PostponedInit {
                                                                                id: 3,
                                                                                items: vec![
                                                                                    Arg::PostponedInit(
                                                                                        PostponedInit {
                                                                                            id: 4,
                                                                                            items: vec![
                                                                                                Arg::PostponedInit(
                                                                                                    PostponedInit {
                                                                                                        id: 2,
                                                                                                        items: vec![Arg::String(
                                                                                                            "c".to_string()
                                                                                                        )],
                                                                                                    }
                                                                                                )
                                                                                            ],
                                                                                        }
                                                                                    )
                                                                                ],
                                                                            }
                                                                        ),
                                                                        Arg::PostponedInit(
                                                                            PostponedInit {
                                                                                id: 1,
                                                                                items: vec![Arg::String(
                                                                                    "b".to_string()
                                                                                )],
                                                                            }
                                                                        ),
                                                                    ],
                                                                }
                                                            )],
                                                        })],
                                                    }),
                                                    Arg::PostponedInit(PostponedInit {
                                                        id: 1,
                                                        items: vec![Arg::String("b".to_string())],
                                                    }),
                                                ],
                                            })],
                                        })],
                                    }),
                                    Arg::PostponedInit(PostponedInit {
                                        id: 1,
                                        items: vec![Arg::String("b".to_string())],
                                    }),
                                ],
                            })],
                        }),
                        Arg::PostponedInit(PostponedInit {
                            id: 6,
                            items: vec![Arg::String("\0".to_string())],
                        }),
                    ],
                }
            );
            assert_eq!(
                result
                    .carried
                    .string_match_state
                    .get_leftover(config.string.as_str()),
                "".to_string()
            );

            let string = "cbbbb".to_string() + "\0";
            config.string = string;
            let result = start
                .parse_generator(
                    7,
                    &mut mutable_state.clone(),
                    &immutable_state,
                    &config,
                    &mut session,
                )
                .unwrap();
            assert_eq!(
                result.value,
                PostponedInit {
                    id: 7,
                    items: vec![
                        Arg::PostponedInit(PostponedInit {
                            id: 4,
                            items: vec![Arg::PostponedInit(PostponedInit {
                                id: 5,
                                items: vec![
                                    Arg::PostponedInit(PostponedInit {
                                        id: 3,
                                        items: vec![Arg::PostponedInit(PostponedInit {
                                            id: 4,
                                            items: vec![Arg::PostponedInit(PostponedInit {
                                                id: 5,
                                                items: vec![
                                                    Arg::PostponedInit(PostponedInit {
                                                        id: 3,
                                                        items: vec![Arg::PostponedInit(PostponedInit {
                                                            id: 4,
                                                            items: vec![Arg::PostponedInit(
                                                                PostponedInit {
                                                                    id: 5,
                                                                    items: vec![
                                                                        Arg::PostponedInit(
                                                                            PostponedInit {
                                                                                id: 3,
                                                                                items: vec![
                                                                                    Arg::PostponedInit(
                                                                                        PostponedInit {
                                                                                            id: 4,
                                                                                            items: vec![
                                                                                                Arg::PostponedInit(
                                                                                                    PostponedInit {
                                                                                                        id: 5,
                                                                                                        items: vec![
                                                                                                            Arg::PostponedInit(
                                                                                                                PostponedInit {
                                                                                                                    id: 3,
                                                                                                                    items: vec![
                                                                                                                        Arg::PostponedInit(
                                                                                                                            PostponedInit {
                                                                                                                                id: 4,
                                                                                                                                items: vec![
                                                                                                                                    Arg::PostponedInit(
                                                                                                                                        PostponedInit {
                                                                                                                                            id: 2,
                                                                                                                                            items: vec![Arg::String(
                                                                                                                                                "c".to_string()
                                                                                                                                            )],
                                                                                                                                        }
                                                                                                                                    )
                                                                                                                                ],
                                                                                                                            }
                                                                                                                        )
                                                                                                                    ],
                                                                                                                }
                                                                                                            ),
                                                                                                            Arg::PostponedInit(
                                                                                                                PostponedInit {
                                                                                                                    id: 1,
                                                                                                                    items: vec![Arg::String(
                                                                                                                        "b".to_string()
                                                                                                                    )],
                                                                                                                }
                                                                                                            ),
                                                                                                        ],
                                                                                                    }
                                                                                                )
                                                                                            ],
                                                                                        }
                                                                                    )
                                                                                ],
                                                                            }
                                                                        ),
                                                                        Arg::PostponedInit(
                                                                            PostponedInit {
                                                                                id: 1,
                                                                                items: vec![Arg::String(
                                                                                    "b".to_string()
                                                                                )],
                                                                            }
                                                                        ),
                                                                    ],
                                                                }
                                                            )],
                                                        })],
                                                    }),
                                                    Arg::PostponedInit(PostponedInit {
                                                        id: 1,
                                                        items: vec![Arg::String("b".to_string())],
                                                    }),
                                                ],
                                            })],
                                        })],
                                    }),
                                    Arg::PostponedInit(PostponedInit {
                                        id: 1,
                                        items: vec![Arg::String("b".to_string())],
                                    }),
                                ],
                            })],
                        }),
                        Arg::PostponedInit(PostponedInit {
                            id: 6,
                            items: vec![Arg::String("\0".to_string())],
                        }),
                    ],
                }
            );
            assert_eq!(
                result
                    .carried
                    .string_match_state
                    .get_leftover(config.string.as_str()),
                "".to_string()
            );

            let string = "ab".to_string() + "\0";
            config.string = string;
            let result = start
                .parse_generator(
                    7,
                    &mut mutable_state.clone(),
                    &immutable_state,
                    &config,
                    &mut session,
                )
                .unwrap();
            assert_eq!(
                result.value,
                //PostponedInit { id: 7, items: [PostponedInit(PostponedInit { id: 4, items: [PostponedInit(PostponedInit { id: 5, items: [PostponedInit(PostponedInit { id: 3, items: [PostponedInit(PostponedInit { id: 0, items: [String("a")] })] }), PostponedInit(PostponedInit { id: 1, items: [String("b")] })] })] }), PostponedInit(PostponedInit { id: 6, items: [String(" ")] })] }
                PostponedInit {
                    id: 7,
                    items: vec![
                        Arg::PostponedInit(PostponedInit {
                            id: 4,
                            items: vec![Arg::PostponedInit(PostponedInit {
                                id: 5,
                                items: vec![
                                    Arg::PostponedInit(PostponedInit {
                                        id: 3,
                                        items: vec![Arg::PostponedInit(PostponedInit {
                                            id: 0,
                                            items: vec![Arg::String("a".to_string())],
                                        })],
                                    }),
                                    Arg::PostponedInit(PostponedInit {
                                        id: 1,
                                        items: vec![Arg::String("b".to_string())],
                                    }),
                                ],
                            })],
                        }),
                        Arg::PostponedInit(PostponedInit {
                            id: 6,
                            items: vec![Arg::String("\0".to_string())],
                        }),
                    ],
                }
            );
            assert_eq!(
                result
                    .carried
                    .string_match_state
                    .get_leftover(config.string.as_str()),
                "".to_string()
            );
        }

    // @dataclass(frozen=True)
    // class X:
    //     x: tuple[Literal["a"], Union[tuple[Union[Literal["b"], Literal["a"]]], X]]
    //
    //
    // @pytest.mark.parametrize(
    //     "start,string",
    //     [
    //         (X, "aa"),
    //         (X, "aaa"),
    //         (X, "aaaa"),
    //         (X, "a" * 5),
    //         (X, "a" * 10),
    //         (X, "a" * 20),
    //         (X, "a" * 40),
    //         (X, "a" * 80),
    //     ],
    // )
    // def test_arithmetic_expression_does_not_fail(start, string):
    //     parse(start, string)
    #[test]
    fn test_arithmetic_expression_does_not_fail() {
        let literal1 = Literal {
            value: "a".to_string(),
        }; //0
        let literal2 = Literal {
            value: "b".to_string(),
        }; //1
        let choice1 = Choice { args: vec![0] }; //2
        // let choice1 = Literal { value: "a".to_string() }; //2
        let choice2 = Choice { args: vec![4, 5] }; //3
        let sequence1 = Sequence { args: vec![2] }; //4
        let sequence2 = Sequence { args: vec![0, 3] }; //5
        let end = Literal {
            value: "\0".to_string(),
        }; //6
        let start = Sequence { args: vec![5, 6] }; //7

        let symbol_table = vec![
            Box::new(literal1) as Box<dyn Combinator>,
            Box::new(literal2) as Box<dyn Combinator>,
            Box::new(choice1) as Box<dyn Combinator>,
            Box::new(choice2) as Box<dyn Combinator>,
            Box::new(sequence1) as Box<dyn Combinator>,
            Box::new(sequence2) as Box<dyn Combinator>,
            Box::new(end) as Box<dyn Combinator>,
        ]
            .into_iter()
            .enumerate()
            .map(|(i, x)| (i as Id, x))
            .collect();
        let mut session = Session::default();
        let mut mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();
        let mut config = Config {
            symbol_table,
            string: "".to_string(),
        };

        let string = "aa".to_string() + "\0";
        config.string = string;
        let result = start
            .parse_generator(
                7,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result.value,
            PostponedInit {
                id: 7,
                items: vec![
                    Arg::PostponedInit(PostponedInit {
                        id: 5,
                        items: vec![
                            Arg::PostponedInit(PostponedInit {
                                id: 0,
                                items: vec![Arg::String("a".to_string())],
                            }),
                            Arg::PostponedInit(PostponedInit {
                                id: 3,
                                items: vec![Arg::PostponedInit(PostponedInit {
                                    id: 4,
                                    items: vec![Arg::PostponedInit(PostponedInit {
                                        id: 2,
                                        items: vec![Arg::PostponedInit(PostponedInit {
                                            id: 0,
                                            items: vec![Arg::String("a".to_string())],
                                        })],
                                    })],
                                })],
                            }),
                        ],
                    }),
                    Arg::PostponedInit(PostponedInit {
                        id: 6,
                        items: vec![Arg::String("\0".to_string())],
                    }),
                ],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        let string = "aaa".to_string() + "\0";
        config.string = string;
        let result = start
            .parse_generator(
                7,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        // PostponedInit { id: 7, items: [PostponedInit(PostponedInit { id: 5, items: [PostponedInit(PostponedInit { id: 0, items: [String("a")] }), PostponedInit(PostponedInit { id: 3, items: [PostponedInit(PostponedInit { id: 5, items: [PostponedInit(PostponedInit { id: 0, items: [String("a")] }), PostponedInit(PostponedInit { id: 3, items: [PostponedInit(PostponedInit { id: 4, items: [PostponedInit(PostponedInit { id: 2, items: [PostponedInit(PostponedInit { id: 0, items: [String("a")] })] })] })] })] })] })] }), PostponedInit(PostponedInit { id: 6, items: [String(" ")] })] }
        assert_eq!(
            result.value,
            PostponedInit {
                id: 7,
                items: vec![
                    Arg::PostponedInit(PostponedInit {
                        id: 5,
                        items: vec![
                            Arg::PostponedInit(PostponedInit {
                                id: 0,
                                items: vec![Arg::String("a".to_string())],
                            }),
                            Arg::PostponedInit(PostponedInit {
                                id: 3,
                                items: vec![Arg::PostponedInit(PostponedInit {
                                    id: 5,
                                    items: vec![
                                        Arg::PostponedInit(PostponedInit {
                                            id: 0,
                                            items: vec![Arg::String("a".to_string())],
                                        }),
                                        Arg::PostponedInit(PostponedInit {
                                            id: 3,
                                            items: vec![Arg::PostponedInit(PostponedInit {
                                                id: 4,
                                                items: vec![Arg::PostponedInit(PostponedInit {
                                                    id: 2,
                                                    items: vec![Arg::PostponedInit(
                                                        PostponedInit {
                                                            id: 0,
                                                            items: vec![Arg::String(
                                                                "a".to_string()
                                                            )],
                                                        }
                                                    )],
                                                })],
                                            })],
                                        }),
                                    ],
                                })],
                            }),
                        ],
                    }),
                    Arg::PostponedInit(PostponedInit {
                        id: 6,
                        items: vec![Arg::String("\0".to_string())],
                    }),
                ],
            }
        );
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        let string = "aaaa".to_string() + "\0";
        config.string = string;
        let result = start
            .parse_generator(
                7,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(result.value, PostponedInit { id: 7, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] })] })] })] })] })] })] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        let string = "aaaaa".to_string() + "\0";
        config.string = string;
        let result = start
            .parse_generator(
                7,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(result.value, PostponedInit {
            id: 7,
            items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] })] })] })] })] })] })] })] })] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })],
        });
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        // Now just test that parsing doesn't fail
        for i in [10, 20, 40, 80].iter() {
            let _string = "a".repeat(*i) + "\0";
            let result = start
                .parse_generator(
                    7,
                    &mut mutable_state.clone(),
                    &immutable_state,
                    &config,
                    &mut session,
                )
                .unwrap();
            assert_eq!(
                result
                    .carried
                    .string_match_state
                    .get_leftover(config.string.as_str()),
                "".to_string()
            );
        }

        // Pretty print session info
        session.pretty_print();
    }

    // Test JSON
    // {0: Sequence(args=(1, 50), id=0),
    //  1: Sequence(args=(2,), id=1),
    //  2: Choice(args=(3, Sequence(args=(18, 20, 27), id=17)), id=2),
    //  3: Sequence(args=(4, 7, 48), id=3),
    //  4: Sequence(args=(5, 6), id=4),
    //  5: Regex(pattern=re.compile('\\s*'), id=5),
    //  6: Literal(value_to_match='{', id=6),
    //  7: Choice(args=(8, NoneProxy(id=26)), id=7),
    //  8: Sequence(args=(9, 46), id=8),
    //  9: Sequence(args=(10, 13, 15), id=9),
    //  10: Sequence(args=(11,), id=10),
    //  11: Sequence(args=(Regex(pattern=re.compile('\\s*'), id=5), 12), id=11),
    //  12: Regex(pattern=re.compile('"[^"]*"'), id=12),
    //  13: Sequence(args=(Regex(pattern=re.compile('\\s*'), id=5), 14), id=13),
    //  14: Literal(value_to_match=':', id=14),
    //  15: Sequence(args=(16,), id=15),
    //  16: Choice(args=(3, 17, Sequence(args=(11,), id=10), 29, 37, 43), id=16),
    //  17: Sequence(args=(18, 20, 27), id=17),
    //  18: Sequence(args=(Regex(pattern=re.compile('\\s*'), id=5), 19), id=18),
    //  19: Literal(value_to_match='[', id=19),
    //  20: Choice(args=(21, 26), id=20),
    //  21: Sequence(args=(15, 22), id=21),
    //  22: Repeat(args=(23,), id=22),
    //  23: Sequence(args=(24, 15), id=23),
    //  24: Sequence(args=(Regex(pattern=re.compile('\\s*'), id=5), 25), id=24),
    //  25: Literal(value_to_match=',', id=25),
    //  26: NoneProxy(id=26),
    //  27: Sequence(args=(Regex(pattern=re.compile('\\s*'), id=5), 28), id=27),
    //  28: Literal(value_to_match=']', id=28),
    //  29: Sequence(args=(30,), id=29),
    //  30: Choice(args=(31, 34), id=30),
    //  31: Sequence(args=(32,), id=31),
    //  32: Sequence(args=(Regex(pattern=re.compile('\\s*'), id=5), 33), id=32),
    //  33: Regex(pattern=re.compile('-?(([1-9]\\d*|0)\\.\\d*|(\\.\\d+))(e[+-]?\\d+)?|inf'), id=33),
    //  34: Sequence(args=(35,), id=34),
    //  35: Sequence(args=(Regex(pattern=re.compile('\\s*'), id=5), 36), id=35),
    //  36: Regex(pattern=re.compile('-?((0|[1-9]\\d*))'), id=36),
    //  37: Sequence(args=(38,), id=37),
    //  38: Choice(args=(39, 41), id=38),
    //  39: Sequence(args=(Regex(pattern=re.compile('\\s*'), id=5), 40), id=39),
    //  40: Literal(value_to_match='true', id=40),
    //  41: Sequence(args=(Regex(pattern=re.compile('\\s*'), id=5), 42), id=41),
    //  42: Literal(value_to_match='false', id=42),
    //  43: Sequence(args=(44,), id=43),
    //  44: Sequence(args=(Regex(pattern=re.compile('\\s*'), id=5), 45), id=44),
    //  45: Literal(value_to_match='null', id=45),
    //  46: Repeat(args=(47,), id=46),
    //  47: Sequence(args=(Sequence(args=(Regex(pattern=re.compile('\\s*'), id=5), 25), id=24), Sequence(args=(10, 13, 15), id=9)), id=47),
    //  48: Sequence(args=(Regex(pattern=re.compile('\\s*'), id=5), 49), id=48),
    //  49: Literal(value_to_match='}', id=49),
    //  50: Literal(value_to_match='\x00', id=50)}
    #[test_case("test/data/generated_0001.json"; "generated_0001.json")]
    #[test_case("test/data/generated_0005.json"; "generated_0005.json")]
    #[test_case("test/data/generated_0050.json"; "generated_0050.json")]
    #[test_case("test/data/generated_0500.json"; "generated_0500.json")]
    #[test_case("test/data/generated_5000.json"; "generated_5000.json")]
    fn test_json(path: &str) {
        let symbol_table: HashMap<Id, Box<dyn Combinator>> = vec![
            (
                0,
                Box::new(Sequence { args: vec![1, 50] }) as Box<dyn Combinator>,
            ),
            (
                1,
                Box::new(Sequence { args: vec![2] }) as Box<dyn Combinator>,
            ),
            (
                2,
                Box::new(Choice { args: vec![3, 17] }) as Box<dyn Combinator>,
            ),
            (
                3,
                Box::new(Sequence {
                    args: vec![4, 7, 48],
                }) as Box<dyn Combinator>,
            ),
            (
                4,
                Box::new(Sequence { args: vec![5, 6] }) as Box<dyn Combinator>,
            ),
            (
                5,
                Box::new(Regex::new(r"\s*".to_string())) as Box<dyn Combinator>,
            ),
            (
                6,
                Box::new(Literal {
                    value: "{".to_string(),
                }) as Box<dyn Combinator>,
            ),
            (
                7,
                Box::new(Choice { args: vec![8, 26] }) as Box<dyn Combinator>,
            ),
            (
                8,
                Box::new(Sequence { args: vec![9, 46] }) as Box<dyn Combinator>,
            ),
            (
                9,
                Box::new(Sequence {
                    args: vec![10, 13, 15],
                }) as Box<dyn Combinator>,
            ),
            (
                10,
                Box::new(Sequence { args: vec![11] }) as Box<dyn Combinator>,
            ),
            (
                11,
                Box::new(Sequence { args: vec![5, 12] }) as Box<dyn Combinator>,
            ),
            (
                12,
                Box::new(Regex::new(r#""[^"]*""#.to_string())) as Box<dyn Combinator>,
            ),
            (
                13,
                Box::new(Sequence { args: vec![5, 14] }) as Box<dyn Combinator>,
            ),
            (
                14,
                Box::new(Literal {
                    value: ":".to_string(),
                }) as Box<dyn Combinator>,
            ),
            (
                15,
                Box::new(Sequence { args: vec![16] }) as Box<dyn Combinator>,
            ),
            (
                16,
                Box::new(Choice {
                    args: vec![3, 17, 10, 29, 37, 43],
                }) as Box<dyn Combinator>,
            ),
            (
                17,
                Box::new(Sequence {
                    args: vec![18, 20, 27],
                }) as Box<dyn Combinator>,
            ),
            (
                18,
                Box::new(Sequence { args: vec![5, 19] }) as Box<dyn Combinator>,
            ),
            (
                19,
                Box::new(Literal {
                    value: "[".to_string(),
                }) as Box<dyn Combinator>,
            ),
            (
                20,
                Box::new(Choice { args: vec![21, 26] }) as Box<dyn Combinator>,
            ),
            (
                21,
                Box::new(Sequence { args: vec![15, 22] }) as Box<dyn Combinator>,
            ),
            (22, Box::new(Repeat { arg: 23 }) as Box<dyn Combinator>),
            (
                23,
                Box::new(Sequence { args: vec![24, 15] }) as Box<dyn Combinator>,
            ),
            (
                24,
                Box::new(Sequence { args: vec![5, 25] }) as Box<dyn Combinator>,
            ),
            (
                25,
                Box::new(Literal {
                    value: ",".to_string(),
                }) as Box<dyn Combinator>,
            ),
            (26, Box::new(NoneProxy {}) as Box<dyn Combinator>),
            (
                27,
                Box::new(Sequence { args: vec![5, 28] }) as Box<dyn Combinator>,
            ),
            (
                28,
                Box::new(Literal {
                    value: "]".to_string(),
                }) as Box<dyn Combinator>,
            ),
            (
                29,
                Box::new(Sequence { args: vec![30] }) as Box<dyn Combinator>,
            ),
            (
                30,
                Box::new(Choice { args: vec![31, 34] }) as Box<dyn Combinator>,
            ),
            (
                31,
                Box::new(Sequence { args: vec![32] }) as Box<dyn Combinator>,
            ),
            (
                32,
                Box::new(Sequence { args: vec![5, 33] }) as Box<dyn Combinator>,
            ),
            (
                33,
                Box::new(Regex::new(
                    r"-?(([1-9]\d*|0)\.\d*|(\.\d+))(e[+-]?\d+)?|inf".to_string(),
                )) as Box<dyn Combinator>,
            ),
            (
                34,
                Box::new(Sequence { args: vec![35] }) as Box<dyn Combinator>,
            ),
            (
                35,
                Box::new(Sequence { args: vec![5, 36] }) as Box<dyn Combinator>,
            ),
            (
                36,
                Box::new(Regex::new(r"-?((0|[1-9]\d*))".to_string())) as Box<dyn Combinator>,
            ),
            (
                37,
                Box::new(Sequence { args: vec![38] }) as Box<dyn Combinator>,
            ),
            (
                38,
                Box::new(Choice { args: vec![39, 41] }) as Box<dyn Combinator>,
            ),
            (
                39,
                Box::new(Sequence { args: vec![5, 40] }) as Box<dyn Combinator>,
            ),
            (
                40,
                Box::new(Literal {
                    value: "true".to_string(),
                }) as Box<dyn Combinator>,
            ),
            (
                41,
                Box::new(Sequence { args: vec![5, 42] }) as Box<dyn Combinator>,
            ),
            (
                42,
                Box::new(Literal {
                    value: "false".to_string(),
                }) as Box<dyn Combinator>,
            ),
            (
                43,
                Box::new(Sequence { args: vec![44] }) as Box<dyn Combinator>,
            ),
            (
                44,
                Box::new(Sequence { args: vec![5, 45] }) as Box<dyn Combinator>,
            ),
            (
                45,
                Box::new(Literal {
                    value: "null".to_string(),
                }) as Box<dyn Combinator>,
            ),
            (46, Box::new(Repeat { arg: 47 }) as Box<dyn Combinator>),
            (
                47,
                Box::new(Sequence { args: vec![24, 9] }) as Box<dyn Combinator>,
            ),
            (
                48,
                Box::new(Sequence { args: vec![5, 49] }) as Box<dyn Combinator>,
            ),
            (
                49,
                Box::new(Literal {
                    value: "}".to_string(),
                }) as Box<dyn Combinator>,
            ),
            (
                50,
                Box::new(Literal {
                    value: "\0".to_string(),
                }) as Box<dyn Combinator>,
            ),
        ]
            .into_iter()
            .map(|(i, x)| (i as Id, x))
            .collect();
        let start = Sequence { args: vec![1, 50] };
        let start_id = 0;
        let mut mutable_state = MutableState::new();
        let immutable_state = ImmutableState::new();
        let mut config = Config {
            symbol_table,
            string: "".to_string(),
        };
        let mut session = Session::default();

        let string = r#"{"a": 1, "b": 2}"#.to_string() + "\0";
        config.string = string;
        let result = start
            .parse_generator(
                start_id,
                &mut mutable_state.clone(),
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        let mut session = Session::default();
        println!("----------------------------------------");
        println!("Loading JSON from {:?}", path);
        let mut file = File::open(path).unwrap();
        let mut contents = String::new();
        file.read_to_string(&mut contents).unwrap();

        config.string = contents.to_string() + "\0";
        let result = start
            .parse_generator(
                start_id,
                &mut mutable_state,
                &immutable_state,
                &config,
                &mut session,
            )
            .unwrap();
        assert_eq!(
            result
                .carried
                .string_match_state
                .get_leftover(config.string.as_str()),
            "".to_string()
        );

        session.pretty_print();
    }
}
