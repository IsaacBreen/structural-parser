use crate::base_traits::{Combinator, Id};
use crate::combinator::combinators::{Choice, Repeat};
use crate::other::config::Config;
use crate::other::postponed_init::PostponedInit;
use crate::other::result::ParseResult;
use crate::other::session::Session;
use crate::State;

pub fn persist_until_all_satisfied(
    p0: &String,
    id: Id,
    p1: &Vec<Id>,
    p2: &State,
    p3: &Config,
    p4: &mut Session,
    p5: fn(&String, Id, &State, &ParseResult) -> State,
    p6: fn(&String, Id, &State, &ParseResult) -> String,
    p7: fn(Id, Vec<PostponedInit>) -> PostponedInit,
) -> Result<ParseResult, String> {
    p4.register_hit("Call: persist_until_all_satisfied");

    let mut parse_result = ParseResult {
        value: p7(id, vec![]),
        leftover: p0.clone(),
        flow: p2.flow.clone(),
    };
    let mut value = p0.clone();
    let mut state = p2.clone();
    let mut continuation_stack = vec![];
    let mut result_values = vec![];
    let mut i = 0;

    while i < p1.len() {
        let sequent_id = p1[i];
        let to = p3.symbol_table.get(&sequent_id).unwrap();
        let mut result = to.parse_generator(
            sequent_id,
            &value,
            &state,
            p3,
            p4,
        );

        if result.is_err() {
            p4.register_hit("Backtrack: persist_until_all_satisfied");
            if continuation_stack.is_empty() {
                return result;
            }
            let (i_prev, value_prev, flow_cursor_before, flow_cursor_after) = continuation_stack.pop().unwrap();
            i = i_prev;
            value = value_prev;
            state = State {
                flow: state.flow.forget_subsequent(flow_cursor_after)
                    .increment(flow_cursor_after)
                    .backtrack_to_cursor(flow_cursor_before),
                ..state
            };
            result_values.truncate(i);
        } else {
            p4.register_hit("Success: persist_until_all_satisfied");
            parse_result = result.unwrap();

            if state.flow.cursor != parse_result.flow.cursor {
                continuation_stack.push((i, value.clone(), state.flow.cursor, parse_result.flow.cursor));
            }

            result_values.push(parse_result.value.clone());

            let value_new = p6(&value, id, &state, &parse_result);
            let state_new = p5(&value, id, &state, &parse_result);
            value = value_new;
            state = state_new;
            i += 1;
        }
    }
    return Ok(ParseResult {
        value: p7(id, result_values),
        leftover: parse_result.leftover.clone(),
        flow: parse_result.flow.clone(),
    })
}


pub fn recurse_without_initial_value<T: Combinator>(
    p0: &String,
    p1: &T,
    id: Id,
    state: &State,
    p3: &Config,
    p4: &mut Session,
    p5: fn(&String, &T, &State, &Config, &mut Session) -> Result<ParseResult, String>,
    p6: fn(&String, Id, &State, &ParseResult) -> State,
    p7: fn(&String, Id, &State, &ParseResult) -> String,
    p8: fn(Id, Vec<PostponedInit>) -> PostponedInit,
    p9: bool,
) -> Result<ParseResult, String> {
    p4.register_hit("Call: recurse_without_initial_value");

    let mut continuation_stack = vec![];
    let mut result_values = vec![];
    let mut state = state.clone();
    let mut value = p0.clone();

    while true {
        p4.register_hit("Iteration: recurse_without_initial_value");
        state = State {
            flow: state.flow.alloc(1),
            ..state
        };
        let mut result = p5(&value, p1, &state, p3, p4);

        if result.is_ok() {
            let mut parse_result = result.as_mut().unwrap();
            if p9 && *value == parse_result.leftover {
                state = State {
                    flow: state.flow.forget_subsequent(state.flow.cursor).increment(state.flow.cursor).backtrack(1),
                    ..state
                };
                parse_result.flow = parse_result.flow.increment(state.flow.cursor);
            }
            if state.flow.get(state.flow.cursor) == usize::from(p9) {
                result_values.push(parse_result.value.clone());
                return Ok(ParseResult {
                    value: p8(id, result_values),
                    leftover: parse_result.leftover.clone(),
                    flow: parse_result.flow.clone(),
                })
            } else if state.flow.get(state.flow.cursor) == usize::from(!p9) {
                result_values.push(parse_result.value.clone());
                continuation_stack.push((value.clone(), state.clone(), state.flow.cursor, parse_result.flow.cursor));

                let state_new = p6(&value, id, &state, &parse_result);
                let value_new = p7(&value, id, &state, &parse_result);
                value = value_new;
                state = state_new;
                continue;
            }
            if *value != parse_result.leftover {
                // The parser consumed some input; discard left-recursion stuff.
                state.left_inject = None;
                state.skip = vec![];
            }
        }

        if state.flow.has_prescribed_future() {
            p4.register_hit("Backtrack: prescribed future");
            state = State {
                flow: state.flow.forget_subsequent(state.flow.cursor).increment(state.flow.cursor).backtrack(1),
                ..state
            };
        } else if !continuation_stack.is_empty() {
            p4.register_hit("Backtrack: pop continuation stack");
            let (value_prev, state_prev, flow_cursor_before, flow_cursor_after) = continuation_stack.pop().unwrap();
            value = value_prev;
            state = State {
                flow: state.flow.backtrack_to_cursor(flow_cursor_before).backtrack(1).forget_subsequent(flow_cursor_after),
                ..state_prev
            };
            if p9 && state.flow.get(flow_cursor_before) == 0 {
                state = State {
                    flow: state.flow.increment(flow_cursor_before),
                    ..state
                };
            } else {
                state = State {
                    flow: state.flow.increment(flow_cursor_after),
                    ..state
                };
            }
            result_values.pop();
        } else {
            return Err("Invalid flow".to_string());
        }
    }
    return Err("Invalid flow".to_string());
}


pub fn recurse_with_initial_value<T: Combinator>(
    p0: &String,
    p1: &T,
    id: Id,
    p2: &State,
    p3: &Config,
    p4: &mut Session,
    p5: fn(&String, &T, &State, &Config, &mut Session) -> Result<ParseResult, String>,
    p6: fn(&String, Id, &State, &ParseResult) -> State,
    p7: fn(&String, Id, &State, &ParseResult) -> String,
    p8: fn(Id, Vec<PostponedInit>) -> PostponedInit,
    p9: bool,
) -> Result<ParseResult, String> {
    p4.register_hit("Call: recurse_with_initial_value");
    let mut state = p2.clone();
    state.flow = state.flow.alloc(1);
    if state.flow.get(state.flow.cursor) == usize::from(!p9) {
        let result = recurse_without_initial_value(p0, p1, id, &state, p3, p4, p5, p6, p7, p8, p9);
        if !p9 || result.is_ok() {
            return result;
        } else {
            state.flow = state.flow.forget_subsequent(state.flow.cursor).increment(state.flow.cursor);
        }
    }

    if state.flow.get(state.flow.cursor) == usize::from(p9) {
        return Ok(ParseResult {
            value: p8(id, vec![]),
            leftover: p0.clone(),
            flow: state.flow.clone(),
        })
    }

    return Err("Invalid flow".to_string());
}