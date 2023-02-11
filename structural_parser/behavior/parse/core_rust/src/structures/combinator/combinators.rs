use crate::base_traits::{Combinator, Id};
use crate::combinator::backtrack::{persist_until_all_satisfied, recurse_with_initial_value, recurse_without_initial_value};
use crate::other::config::Config;
use crate::other::postponed_init::{Arg, PostponedInit};
use crate::other::parseresult::ParseResult;
use crate::other::session::Session;
use crate::other::state::ParseArgs;
use crate::State;

use pyo3::prelude::*;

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
        state: &State,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult, String> {
        session.register_hit("Call: Sequence::parse_generator");

        fn state_step(id: Id, state: &State, result: &ParseResult) -> State {
            let mut state = state.clone();
            if result.carried.string_match_state != state.carried.string_match_state {
                // The input has advanced, so we relax the left-recursion avoidance stuff.
                state.skip = vec![];
                state.left_inject = None;
            }
            state.carried = result.carried.clone();
            state
        }

        fn combine_result_values(id: Id, result_values: Vec<PostponedInit>) -> PostponedInit {
            PostponedInit { id, items: result_values.into_iter().map(|x| Arg::PostponedInit(x)).collect() }
        }

        return persist_until_all_satisfied(
            id,
            &self.args,
            state,
            config,
            session,
            state_step,
            combine_result_values,
        );
    }
}

impl Combinator for Repeat {
    fn parse_generator(
        &self,
        id: Id,
        state: &State,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult, String> {
        session.register_hit("Call: Repeat::parse_generator");

        fn state_step(id: Id, state: &State, result: &ParseResult) -> State {
            // assert!(state.carried.flow.cursor <= result.clone().carried.flow.cursor);
            // let state_flow_truncated = &state.carried.flow.history[..state.carried.flow.cursor];
            // let result_flow_truncated = &result.clone().carried.flow.history[..state.carried.flow.cursor];
            // assert_eq!(result_flow_truncated, state_flow_truncated);

            let mut state = state.clone();
            state.carried = result.carried.clone();
            state
        }

        fn combine_result_values(id: Id, result_values: Vec<PostponedInit>) -> PostponedInit {
            PostponedInit { id, items: result_values.into_iter().map(|x| Arg::PostponedInit(x)).collect() }
        }

        fn parse_inner(to: &Repeat, state: &State, config: &Config, session: &mut Session) -> Result<ParseResult, String> {
            // Parse with the inner combinator
            config.symbol_table.get(&to.arg).unwrap().parse_generator(to.arg, &state, config, session)
        }

        return recurse_with_initial_value(
            self,
            id,
            state,
            config,
            session,
            parse_inner,
            state_step,
            combine_result_values,
            true,
        );
    }
}

impl Combinator for Choice {
    fn parse_generator(
        &self,
        id: Id,
        state: &State,
        config: &Config,
        session: &mut Session,
    ) -> Result<ParseResult, String> {
        session.register_hit("Call: Choice::parse_generator");

        // Left-inject
        if let Some((ParseArgs { value: left_inject_string_state, to: left_inject_id }, left_inject_result)) = &state.left_inject {
            if *left_inject_string_state == state.carried.string_match_state && *left_inject_id == id {
                session.register_hit("Left-inject");
                let mut left_inject_result = left_inject_result.clone();
                left_inject_result.carried.flow = state.carried.flow.clone();
                left_inject_result.value = PostponedInit { id, items: vec![Arg::PostponedInit(left_inject_result.value)] };
                return Ok(left_inject_result);
            }
        }

        // Skip
        if state.skip.contains(&ParseArgs { value: state.carried.string_match_state.clone(), to: id }) {
            session.register_hit("Skip");
            return Err("Mismatch".to_string());
        }

        let mut state = state.clone();

        state.skip.push(ParseArgs { value: state.carried.string_match_state.clone(), to: id });

        fn state_step(id: Id, state: &State, result: &ParseResult) -> State {
            let mut state = state.clone();
            state.left_inject = Option::from((ParseArgs { value: state.carried.string_match_state.clone(), to: id }, result.clone()));
            state.carried.flow = result.carried.flow.clone();
            state
        }

        fn combine_result_values(id: Id, result_values: Vec<PostponedInit>) -> PostponedInit {
            let final_result = result_values.into_iter().last().unwrap();
            PostponedInit { id, items: vec![Arg::PostponedInit(final_result)] }
        }

        fn make_choice(
            to: &Choice,
            state: &State,
            config: &Config,
            session: &mut Session,
        ) -> Result<ParseResult, String> {
            session.register_hit("Call: Choice::make_choice");

            let mut state = state.clone();

            pub fn get_most_significant_bit(x: usize) -> usize {
                let mut x = x;
                let mut msb = 0;
                while x > 0 {
                    x >>= 1;
                    msb += 1;
                }
                msb
            }

            state.carried.flow = state.carried.flow.alloc(get_most_significant_bit(to.args.len()));

            let tos_ids = to.args.clone();
            let tos = tos_ids.iter().map(|x| config.symbol_table.get(x).unwrap()).collect::<Vec<&Box<dyn Combinator>>>();
            while true {
                let i = state.carried.flow.get(state.carried.flow.cursor);

                if i >= tos.len() {
                    assert!(!state.carried.flow.backtracking());
                    return Err("Backtrack".to_string());
                }

                let result = tos[i].parse_generator(tos_ids[i], &state, config, session);

                if result.is_ok() {
                    session.register_hit("Choice::make_choice: Success");
                    return result;
                }

                if i + 1 == tos.len() {
                    return result;
                }

                state.carried.flow = state.carried.flow.forget_subsequent(state.carried.flow.cursor).increment(state.carried.flow.cursor);
                session.register_hit("Choice::make_choice: Backtrack");
            }
            return Err("Should not happen".to_string());
        }

        return recurse_without_initial_value(
            self,
            id,
            &state,
            config,
            session,
            make_choice,
            state_step,
            combine_result_values,
            false,
        );
    }
}


#[cfg(test)]
mod tests {
    use std::collections::HashMap;

    use crate::base_traits::{Combinator, Id};
    use crate::other::config::Config;
    use crate::other::postponed_init::{Arg, PostponedInit};
    use crate::other::parseresult::ParseResult;
    use crate::other::session::Session;
    use crate::State;
    use crate::terminal::terminals::Literal;

    use super::*;


    #[test]
    fn test_sequence() {
        let literal1 = Literal { value: "abc".to_string() };
        let literal2 = Literal { value: "def".to_string() };
        let sequence = Sequence { args: vec![0, 1] };
        let symbol_table =vec![literal1, literal2].into_iter().enumerate().map(|(i, x)| (i as Id, Box::new(x) as Box<dyn Combinator>)).collect();
        let mut session = Session::new();
        let state = State::new();
        let string = "abcdef".to_string();
        let config = Config { symbol_table, string: string};
        let result = sequence.parse_generator(2, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("abc".to_string())] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("def".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        session.pretty_print();
    }

    #[test]
    fn test_choice() {
        let literal1 = Literal { value: "abc".to_string() };
        let literal2 = Literal { value: "def".to_string() };
        let choice = Choice { args: vec![0, 1] };
        let symbol_table: HashMap<Id, Box<dyn Combinator>> = vec![literal1, literal2].into_iter().enumerate().map(|(i, x)| (i as Id, Box::new(x) as Box<dyn Combinator>)).collect();
        let mut session = Session::new();
        let state = State::new();
        let string = "abcdef".to_string();
        let mut config = Config { symbol_table: symbol_table, string: string};

        let result = choice.parse_generator(2,  &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("abc".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "def".to_string());

        let string = "def".to_string();
        config.string = string.to_string();;
        let result = choice.parse_generator(2, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("def".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());
    }

    #[test]
    fn test_repeat() {
        let literal1 = Literal { value: "abc".to_string() };
        let repeat = Repeat { arg: 0 };
        let symbol_table =vec![literal1].into_iter().enumerate().map(|(i, x)| (i as Id, Box::new(x) as Box<dyn Combinator>)).collect();
        let mut session = Session::new();
        let state = State::new();
        let mut config = Config { symbol_table, string: "".to_string() };

        let string = "";
        let result = repeat.parse_generator(1, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 1, items: vec![] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "abc";
        config.string = string.to_string();
        let result = repeat.parse_generator(1, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 1, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("abc".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "abcabc";
        config.string = string.to_string();
        let result = repeat.parse_generator(1, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 1, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("abc".to_string())] }), Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("abc".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "abcabcabc";
        config.string = string.to_string();
        let result = repeat.parse_generator(1, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 1, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("abc".to_string())] }), Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("abc".to_string())] }), Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("abc".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "def";
        config.string = string.to_string();
        let result = repeat.parse_generator(1, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 1, items: vec![] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "def".to_string());

        let string = "abcdef";
        config.string = string.to_string();
        let result = repeat.parse_generator(1, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 1, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("abc".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "def".to_string());


        let string = "abcab";
        config.string = string.to_string();
        let result = repeat.parse_generator(1, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 1, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("abc".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "ab".to_string());

        for i in 0..5 {
            let string = "abc".repeat(i) + "ab";
            config.string = string.to_string();
            let result = repeat.parse_generator(1, &state, &config, &mut session).unwrap();
            assert_eq!(result.value, PostponedInit { id: 1, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("abc".to_string())] }); i] });
            assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "ab".to_string());
        }
    }

    #[test]
    fn test_recursive_b_ba_baa_baaa_etc() {
        let literal1 = Literal { value: "a".to_string() };
        let literal2 = Literal { value: "b".to_string() };
        let choice = Choice { args: vec![3, 1] };
        let sequence = Sequence { args: vec![4, 0] };
        let class = Sequence { args: vec![2] };
        let END = Literal { value: "\0".to_string() };
        let start = Sequence { args: vec![4, 5] };

        let symbol_table =vec![Box::new(literal1.clone()) as Box<dyn Combinator>, Box::new(literal2.clone()) as Box<dyn Combinator>, Box::new(choice) as Box<dyn Combinator>, Box::new(sequence) as Box<dyn Combinator>, Box::new(class) as Box<dyn Combinator>, Box::new(END) as Box<dyn Combinator>].into_iter().enumerate().map(|(i, x)| (i as Id, x)).collect();
        let mut session = Session::new();
        let state = State::new();
        let mut config = Config { symbol_table, string: "".to_string() };

        for i in 0..10 {
            let string = "b".to_string() + &"a".repeat(i) + "\0";
            config.string = string.to_string();
            let result = start.parse_generator(7, &state, &config, &mut session).unwrap();

            fn construct_expected_without_end(i: usize) -> PostponedInit {
                if i == 0 {
                    PostponedInit { id: 4, items: vec![Arg::PostponedInit (PostponedInit{ id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] })] })] }
                } else {
                    PostponedInit { id: 4, items: vec![Arg::PostponedInit (PostponedInit { id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(construct_expected_without_end(i - 1)), Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] })] }
                }
            }

            fn construct_expected(i: usize) -> PostponedInit {
                PostponedInit { id: 7, items: vec![Arg::PostponedInit(construct_expected_without_end(i)), Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::String("\0".to_string())] })] }
            }

            assert_eq!(result.value, construct_expected(i));
            assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());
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
        let literal1 = Literal { value: "a".to_string() };
        let literal2 = Literal { value: "b".to_string() };
        let literal3 = Literal { value: "c".to_string() };
        let choice = Choice { args: vec![4, 5, 2] };
        let sequence1 = Sequence { args: vec![3, 0] };
        let sequence2 = Sequence { args: vec![3, 1] };
        let END = Literal { value: "\0".to_string() };
        let start = Sequence { args: vec![3, 6] };

        let symbol_table =vec![
                Box::new(literal1.clone()) as Box<dyn Combinator>,
                Box::new(literal2.clone()) as Box<dyn Combinator>,
                Box::new(literal3) as Box<dyn Combinator>,
                Box::new(choice) as Box<dyn Combinator>,
                Box::new(sequence1) as Box<dyn Combinator>,
                Box::new(sequence2) as Box<dyn Combinator>,
                Box::new(END) as Box<dyn Combinator>,
            ].into_iter().enumerate().map(|(i, x)| (i as Id, x)).collect();
        let mut session = Session::new();
        let state = State::new();
        let mut config = Config { symbol_table, string: "".to_string() };

        for i in 0..5 {
            let string = "c".to_string() + &"a".repeat(i) + "\0";
            config.string = string.to_string();
            let result = start.parse_generator(7, &state, &config, &mut session).unwrap();

            fn construct_expected_without_end(i: usize) -> PostponedInit {
                if i == 0 {
                    PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::String("c".to_string())] })] }
                } else {
                    PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(construct_expected_without_end(i - 1)), Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] }
                }
            }

            fn construct_expected(i: usize) -> PostponedInit {
                PostponedInit { id: 7, items: vec![Arg::PostponedInit(construct_expected_without_end(i)), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })] }
            }

            assert_eq!(result.value, construct_expected(i));
            assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());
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
        let literal1 = Literal { value: "a".to_string() };
        let literal2 = Literal { value: "b".to_string() };
        let literal3 = Literal { value: "c".to_string() };
        let choice = Choice { args: vec![4, 1, 2] };
        let sequence1 = Sequence { args: vec![3, 0] };
        let END = Literal { value: "\0".to_string() };
        let start = Sequence { args: vec![3, 5] };

        let symbol_table =vec![
                Box::new(literal1.clone()) as Box<dyn Combinator>,
                Box::new(literal2.clone()) as Box<dyn Combinator>,
                Box::new(literal3.clone()) as Box<dyn Combinator>,
                Box::new(choice) as Box<dyn Combinator>,
                Box::new(sequence1) as Box<dyn Combinator>,
                Box::new(END) as Box<dyn Combinator>,
            ].into_iter().enumerate().map(|(i, x)| (i as Id, x)).collect();
        let mut session = Session::new();
        let state = State::new();
        let mut config = Config { symbol_table, string: "".to_string() };

        let string = "b".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(6, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 6, items: vec![Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "c".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(6, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 6, items: vec![Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::String("c".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "ba".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(6, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 6, items: vec![Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] }), Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "ca".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(6, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 6, items: vec![Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::String("c".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] }), Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "baa".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(6, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 6, items: vec![Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] }), Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] }), Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "caa".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(6, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 6, items: vec![Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::String("c".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] }), Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] }), Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());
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

    fn test_recursive_nested_choice() {
        let literal1 = Literal { value: "a".to_string() };
        let literal2 = Literal { value: "b".to_string() };
        let literal3 = Literal { value: "c".to_string() };
        let choice1 = Choice { args: vec![4, 0] };
        let choice2 = Choice { args: vec![5, 2] };
        let sequence = Sequence { args: vec![3, 1] };
        let END = Literal { value: "\0".to_string() };
        let start = Sequence { args: vec![4, 6] };

        let symbol_table =vec![
                Box::new(literal1.clone()) as Box<dyn Combinator>,
                Box::new(literal2.clone()) as Box<dyn Combinator>,
                Box::new(literal3.clone()) as Box<dyn Combinator>,
                Box::new(choice1) as Box<dyn Combinator>,
                Box::new(choice2) as Box<dyn Combinator>,
                Box::new(sequence) as Box<dyn Combinator>,
                Box::new(END) as Box<dyn Combinator>,
            ].into_iter().enumerate().map(|(i, x)| (i as Id, x)).collect();
        let mut session = Session::new();
        let state = State::new();
        let mut config = Config { symbol_table, string: "".to_string() };

        let string = "c".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(7, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 7, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::String("c".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "cb".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(7, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 7, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::String("c".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] })] })] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "cbb".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(7, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 7, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::String("c".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] })] })] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] })] })] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "cbbb".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(7, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 7, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::String("c".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] })] })] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] })] })] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] })] })] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "ab".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(7, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 7, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "abb".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(7, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 7, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "abbb".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(7, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 7, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("b".to_string())] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());
    }

    // def test_recursive_double2():
    //     @dataclass(frozen=True)
    //     class X:
    //         x: Union[tuple[X, X], Literal["b"]]
    //
    //     execute_test_case(TestCase(cls=X, string="b", expected=X(x="b")))
    //     execute_test_case(TestCase(cls=X, string="bb", expected=X(x=(X(x="b"), X(x="b")))))
    #[test]
    fn test_recursive_double2() {
        let literal1 = Literal { value: "b".to_string() };
        let choice = Choice { args: vec![2, 0] };
        let sequence = Sequence { args: vec![1, 1] };
        let END = Literal { value: "\0".to_string() };
        let start = Sequence { args: vec![1, 3] };

        let symbol_table =vec![
                Box::new(literal1.clone()) as Box<dyn Combinator>,
                Box::new(choice) as Box<dyn Combinator>,
                Box::new(sequence) as Box<dyn Combinator>,
                Box::new(END) as Box<dyn Combinator>,
            ].into_iter().enumerate().map(|(i, x)| (i as Id, x)).collect();
        let mut session = Session::new();
        let state = State::new();
        let mut config = Config { symbol_table, string: "".to_string() };

        // let string = "b".to_string() + "\0";
        // config.string = string.to_string();
        // let result = start.parse_generator(4, &state, &config, &mut session).unwrap();
        // assert_eq!(result.value, PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("b".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::String("\0".to_string())] })] });
        // assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "bb".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(4, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("b".to_string())] })] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("b".to_string())] })] })] })] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());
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
        let literal1 = Literal { value: "a".to_string() }; //0
        let literal2 = Literal { value: "b".to_string() }; //1
        let choice1 = Choice { args: vec![0] }; //2
        // let choice1 = Literal { value: "a".to_string() }; //2
        let choice2 = Choice { args: vec![4, 5] }; //3
        let sequence1 = Sequence { args: vec![2] }; //4
        let sequence2 = Sequence { args: vec![0, 3] }; //5
        let END = Literal { value: "\0".to_string() }; //6
        let start = Sequence { args: vec![5, 6] }; //7

        let symbol_table =vec![
                Box::new(literal1.clone()) as Box<dyn Combinator>,
                Box::new(literal2.clone()) as Box<dyn Combinator>,
                Box::new(choice1.clone()) as Box<dyn Combinator>,
                Box::new(choice2.clone()) as Box<dyn Combinator>,
                Box::new(sequence1.clone()) as Box<dyn Combinator>,
                Box::new(sequence2.clone()) as Box<dyn Combinator>,
                Box::new(END.clone()) as Box<dyn Combinator>,
            ].into_iter().enumerate().map(|(i, x)| (i as Id, x)).collect();
        let mut session = Session::new();
        let state = State::new();
        let mut config = Config { symbol_table, string: "".to_string() };

        let string = "aa".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(7, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 7, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] })] })] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "aaa".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(7, &state, &config, &mut session).unwrap();
        // PostponedInit { id: 7, items: [PostponedInit(PostponedInit { id: 5, items: [PostponedInit(PostponedInit { id: 0, items: [String("a")] }), PostponedInit(PostponedInit { id: 3, items: [PostponedInit(PostponedInit { id: 5, items: [PostponedInit(PostponedInit { id: 0, items: [String("a")] }), PostponedInit(PostponedInit { id: 3, items: [PostponedInit(PostponedInit { id: 4, items: [PostponedInit(PostponedInit { id: 2, items: [PostponedInit(PostponedInit { id: 0, items: [String("a")] })] })] })] })] })] })] }), PostponedInit(PostponedInit { id: 6, items: [String(" ")] })] }
        assert_eq!(result.value, PostponedInit { id: 7, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] })] })] })] })] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "aaaa".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(7, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 7, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] })] })] })] })] })] })] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());

        let string = "aaaaa".to_string() + "\0";
        config.string = string.to_string();
        let result = start.parse_generator(7, &state, &config, &mut session).unwrap();
        assert_eq!(result.value, PostponedInit { id: 7, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 5, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] }), Arg::PostponedInit(PostponedInit { id: 3, items: vec![Arg::PostponedInit(PostponedInit { id: 4, items: vec![Arg::PostponedInit(PostponedInit { id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("a".to_string())] })] })] })] })] })] })] })] })] })] })] }), Arg::PostponedInit(PostponedInit { id: 6, items: vec![Arg::String("\0".to_string())] })] });
        assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());


        // Now just test that parsing doesn't fail
        for i in [10, 20, 40, 80].iter() {
            let string = "a".repeat(*i) + "\0";
            let result = start.parse_generator(7, &state, &config, &mut session).unwrap();
            assert_eq!(result.carried.string_match_state.get_leftover(config.string.as_str()), "".to_string());
        }

        // Pretty print session info
        session.pretty_print();
    }
}
