use crate::base_traits::{Combinator, Id};
use crate::combinator::combinators::{Choice, Repeat};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::PostponedInit;
use crate::other::session::Session;
use crate::State;

pub fn persist_until_all_satisfied(
    id: Id,
    p1: &Vec<Id>,
    p2: &State,
    p3: &Config,
    p4: &mut Session,
    p5: fn(Id, &State, &ParseResult) -> State,
    p7: fn(Id, Vec<PostponedInit>) -> PostponedInit,
) -> Result<ParseResult, String> {
    p4.register_hit("Call: persist_until_all_satisfied");

    let mut parse_result = ParseResult {
        value: p7(id, vec![]),
        carried: p2.carried.clone(),
    };
    let mut state = p2.clone();
    let mut continuation_stack = vec![];
    let mut result_values = vec![];
    let mut i = 0;

    while i < p1.len() {
        let sequent_id = p1[i];
        let to = p3.symbol_table.get(&sequent_id).unwrap();
        let mut result = to.parse_generator(sequent_id, &state, p3, p4);

        if result.is_err() {
            p4.register_hit("Backtrack: persist_until_all_satisfied");
            if continuation_stack.is_empty() {
                return result;
            }
            let (i_prev, string_match_state_prev, flow_cursor_before, flow_cursor_after) =
                continuation_stack.pop().unwrap();
            i = i_prev;
            state.carried.flow = state
                .carried
                .flow
                .forget_subsequent(flow_cursor_after)
                .increment(flow_cursor_after)
                .backtrack_to_cursor(flow_cursor_before);
            state.carried.string_match_state = string_match_state_prev;
            result_values.truncate(i);
        } else {
            p4.register_hit("Success: persist_until_all_satisfied");
            parse_result = result.unwrap();

            if state.carried.flow.cursor != parse_result.carried.flow.cursor {
                continuation_stack.push((
                    i,
                    state.carried.string_match_state.clone(),
                    state.carried.flow.cursor,
                    parse_result.carried.flow.cursor,
                ));
            }

            result_values.push(parse_result.value.clone());

            state = p5(id, &state, &parse_result);
            i += 1;
        }
    }
    return Ok(ParseResult {
        value: p7(id, result_values),
        carried: parse_result.carried.clone(),
    });
}

pub fn recurse_without_initial_value<T: Combinator>(
    p1: &T,
    id: Id,
    state: &State,
    p3: &Config,
    p4: &mut Session,
    p5: fn(&T, &State, &Config, &mut Session) -> Result<ParseResult, String>,
    p6: fn(Id, &State, &ParseResult) -> State,
    p8: fn(Id, Vec<PostponedInit>) -> PostponedInit,
    p9: bool,
) -> Result<ParseResult, String> {
    p4.register_hit("Call: recurse_without_initial_value");

    let mut continuation_stack = vec![];
    let mut result_values = vec![];
    let mut state = state.clone();

    while true {
        p4.register_hit("Iteration: recurse_without_initial_value");
        state.carried.flow = state.carried.flow.alloc(1);
        let initial_string_match_state = state.carried.string_match_state.clone();
        let mut result = p5(p1, &state, p3, p4);

        if result.is_ok() {
            let mut parse_result = result.as_mut().unwrap();
            if p9 && parse_result.carried.string_match_state == state.carried.string_match_state {
                state.carried.flow = state
                    .carried
                    .flow
                    .forget_subsequent(state.carried.flow.cursor)
                    .increment(state.carried.flow.cursor)
                    .backtrack(1);
                parse_result.carried.flow = parse_result
                    .carried
                    .flow
                    .increment(state.carried.flow.cursor);
            }
            if state.carried.flow.get(state.carried.flow.cursor) == usize::from(p9) {
                result_values.push(parse_result.value.clone());
                return Ok(ParseResult {
                    value: p8(id, result_values),
                    carried: parse_result.carried.clone(),
                });
            } else if state.carried.flow.get(state.carried.flow.cursor) == usize::from(!p9) {
                result_values.push(parse_result.value.clone());
                continuation_stack.push((
                    state.clone(),
                    state.carried.flow.cursor,
                    parse_result.carried.flow.cursor,
                ));

                state = p6(id, &state, &parse_result);
                continue;
            }
            if parse_result.carried.string_match_state != initial_string_match_state {
                // The parser consumed some input; discard left-recursion stuff.
                state.left_inject = None;
                state.skip = vec![];
            }
        }

        if state.carried.flow.has_prescribed_future() {
            p4.register_hit("Backtrack: prescribed future");
            state.carried.flow = state
                .carried
                .flow
                .forget_subsequent(state.carried.flow.cursor)
                .increment(state.carried.flow.cursor)
                .backtrack(1);
        } else if !continuation_stack.is_empty() {
            p4.register_hit("Backtrack: pop continuation stack");
            let (state_prev, flow_cursor_before, flow_cursor_after) =
                continuation_stack.pop().unwrap();
            let mut state_prev = state_prev;
            state_prev.carried.flow = state
                .carried
                .flow
                .backtrack_to_cursor(flow_cursor_before)
                .backtrack(1)
                .forget_subsequent(flow_cursor_after);
            state = state_prev;
            if p9 && state.carried.flow.get(flow_cursor_before) == 0 {
                state.carried.flow = state.carried.flow.increment(flow_cursor_before);
            } else {
                state.carried.flow = state.carried.flow.increment(flow_cursor_after);
            }
            result_values.pop();
        } else {
            return Err("Invalid flow".to_string());
        }
    }
    return Err("Invalid flow".to_string());
}

pub fn recurse_with_initial_value<T: Combinator>(
    p1: &T,
    id: Id,
    p2: &State,
    p3: &Config,
    p4: &mut Session,
    p5: fn(&T, &State, &Config, &mut Session) -> Result<ParseResult, String>,
    p6: fn(Id, &State, &ParseResult) -> State,
    p8: fn(Id, Vec<PostponedInit>) -> PostponedInit,
    p9: bool,
) -> Result<ParseResult, String> {
    p4.register_hit("Call: recurse_with_initial_value");
    let mut state = p2.clone();
    state.carried.flow = state.carried.flow.alloc(1);
    if state.carried.flow.get(state.carried.flow.cursor) == usize::from(!p9) {
        let result = recurse_without_initial_value(p1, id, &state, p3, p4, p5, p6, p8, p9);
        if !p9 || result.is_ok() {
            return result;
        } else {
            state.carried.flow = state
                .carried
                .flow
                .forget_subsequent(state.carried.flow.cursor)
                .increment(state.carried.flow.cursor);
        }
    }

    if state.carried.flow.get(state.carried.flow.cursor) == usize::from(p9) {
        return Ok(ParseResult {
            value: p8(id, vec![]),
            carried: state.carried.clone(),
        });
    }

    return Err("Invalid flow".to_string());
}
