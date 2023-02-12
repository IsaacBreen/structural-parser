
use crate::base_traits::{Combinator, Id};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::PostponedInit;
use crate::other::session::Session;
use crate::other::state::{ImmutableState, MutableState};

pub fn persist_until_all_satisfied(
    id: Id,
    p1: &Vec<Id>,
    mutable_state: &mut MutableState,
    immutable_state: &ImmutableState,
    p3: &Config,
    session: &mut Session,
    p5: fn(
        Id,
        mutable_state: &mut MutableState,
        immutable_state: &mut ImmutableState,
        &ParseResult,
    ),
    p7: fn(Id, Vec<PostponedInit>) -> PostponedInit,
) -> Result<ParseResult, String> {
    session.register_hit("Call: persist_until_all_satisfied");

    let mut immutable_state = immutable_state.clone();
    let mut continuation_stack = vec![];
    let mut result_values = vec![];
    let mut i = 0;

    loop {
        let sequent_id = p1[i];
        let to = p3.symbol_table.get(&sequent_id).unwrap();
        let result = to.parse_generator(sequent_id, mutable_state, &immutable_state, p3, session);

        if let Ok(parse_result) = result {
            session.register_hit("Success: persist_until_all_satisfied");

            if immutable_state.carried.flow.cursor != parse_result.carried.flow.cursor {
                continuation_stack.push((
                    i,
                    immutable_state.carried.string_match_state.clone(),
                    immutable_state.carried.flow.cursor,
                    parse_result.carried.flow.cursor,
                ));
            }

            p5(id, mutable_state, &mut immutable_state, &parse_result);
            result_values.push(parse_result.value);

            i += 1;

            if i == p1.len() {
                return Ok(ParseResult {
                    value: p7(id, result_values),
                    carried: parse_result.carried,
                });
            }
        } else {
            session.register_hit("Backtrack: persist_until_all_satisfied");
            if continuation_stack.is_empty() {
                return result;
            }
            let (i_prev, string_match_state_prev, flow_cursor_before, flow_cursor_after) =
                continuation_stack.pop().unwrap();
            i = i_prev;
            immutable_state.carried.flow = immutable_state
                .carried
                .flow
                .forget_subsequent(&mut mutable_state.flow, flow_cursor_after)
                .increment(&mut mutable_state.flow, flow_cursor_after)
                .backtrack_to_cursor(flow_cursor_before);
            immutable_state.carried.string_match_state = string_match_state_prev;
            result_values.truncate(i);
        }
    }
}

pub fn recurse_without_initial_value<T: Combinator>(
    p1: &T,
    id: Id,
    mutable_state: &mut MutableState,
    immutable_state: &ImmutableState,
    p3: &Config,
    session: &mut Session,
    p5: fn(
        &T,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        &Config,
        &mut Session,
    ) -> Result<ParseResult, String>,
    p6: fn(
        Id,
        mutable_state: &mut MutableState,
        immutable_state: &mut ImmutableState,
        &ParseResult,
    ),
    p8: fn(Id, Vec<Box<PostponedInit>>) -> PostponedInit,
    p9: bool,
) -> Result<ParseResult, String> {
    session.register_hit("Call: recurse_without_initial_value");

    let mut continuation_stack: Vec<(ImmutableState, usize)> = vec![];
    let mut result_values: Vec<Box<PostponedInit>> = vec![];
    let mut immutable_state = immutable_state.clone();

    loop {
        session.register_hit("Iteration: recurse_without_initial_value");
        immutable_state
            .carried
            .flow
            .alloc(&mut mutable_state.flow, 1);

        if immutable_state.carried.flow.get(&mut mutable_state.flow, immutable_state.carried.flow.cursor) >= 2 {
            if !continuation_stack.is_empty() {
                session.register_hit("Backtrack: pop continuation stack");
                let (state_prev, flow_cursor_after) =
                    continuation_stack.pop().unwrap();
                let flow_cursor_before = state_prev.carried.flow.cursor;
                let mut state_prev = state_prev;
                state_prev.carried.flow = immutable_state
                    .carried
                    .flow
                    .backtrack_to_cursor(flow_cursor_before)
                    .backtrack(1)
                    .forget_subsequent(&mut mutable_state.flow, flow_cursor_after);
                immutable_state = state_prev;
                if p9
                    && immutable_state
                        .carried
                        .flow
                        .get(&mut mutable_state.flow, flow_cursor_before)
                        == 0
                {
                    immutable_state.carried.flow = immutable_state
                        .carried
                        .flow
                        .increment(&mut mutable_state.flow, flow_cursor_before);
                } else {
                    immutable_state.carried.flow = immutable_state
                        .carried
                        .flow
                        .increment(&mut mutable_state.flow, flow_cursor_after);
                }
                result_values.pop();
            } else {
                return Err("Invalid flow".to_string());
            }
            continue;
        }

        let result = p5(p1, mutable_state, &immutable_state, p3, session);

        if result.is_ok() {
            let mut parse_result = result.unwrap();
            if p9
                && parse_result.carried.string_match_state
                    == immutable_state.carried.string_match_state
            {
                let cursor = immutable_state.carried.flow.cursor;
                immutable_state.carried.flow = immutable_state
                    .carried
                    .flow
                    .forget_subsequent(&mut mutable_state.flow, cursor)
                    .increment(&mut mutable_state.flow, cursor)
                    .backtrack(1);
                parse_result.carried.flow = parse_result
                    .carried
                    .flow
                    .increment(&mut mutable_state.flow, cursor);
                if parse_result.carried.flow.get(&mut mutable_state.flow, cursor) >= 2 {
                    continue;
                }
            }

            if immutable_state
                .carried
                .flow
                .get(&mut mutable_state.flow, immutable_state.carried.flow.cursor)
                == usize::from(p9)
            {
                result_values.push(Box::from(parse_result.value));
                return Ok(ParseResult {
                    value: p8(id, result_values),
                    carried: parse_result.carried,
                });
            } else {
                continuation_stack.push((
                    immutable_state.clone(),
                    parse_result.carried.flow.cursor,
                ));
                p6(id, mutable_state, &mut immutable_state, &parse_result);
                result_values.push(Box::from(parse_result.value));
            }
            continue;
        }

        if immutable_state.carried.flow.has_prescribed_future() {
            session.register_hit("Backtrack: prescribed future");
            let cursor = immutable_state.carried.flow.cursor;
            immutable_state.carried.flow = immutable_state
                .carried
                .flow
                .forget_subsequent(&mut mutable_state.flow, cursor)
                .increment(&mut mutable_state.flow, cursor)
                .backtrack(1);
        } else if !continuation_stack.is_empty() {
            session.register_hit("Backtrack: pop continuation stack");
            let (state_prev, flow_cursor_after) =
                continuation_stack.pop().unwrap();
            let flow_cursor_before = state_prev.carried.flow.cursor;
            let mut state_prev = state_prev;
            state_prev.carried.flow = immutable_state
                .carried
                .flow
                .backtrack_to_cursor(flow_cursor_before)
                .backtrack(1)
                .forget_subsequent(&mut mutable_state.flow, flow_cursor_after);
            immutable_state = state_prev;
            if p9
                && immutable_state
                    .carried
                    .flow
                    .get(&mut mutable_state.flow, flow_cursor_before)
                    == 0
            {
                immutable_state.carried.flow = immutable_state
                    .carried
                    .flow
                    .increment(&mut mutable_state.flow, flow_cursor_before);
            } else {
                immutable_state.carried.flow = immutable_state
                    .carried
                    .flow
                    .increment(&mut mutable_state.flow, flow_cursor_after);
            }
            result_values.pop();
        } else {
            return Err("Invalid flow".to_string());
        }
    }
}

pub fn recurse_with_initial_value<T: Combinator>(
    p1: &T,
    id: Id,
    mutable_state: &mut MutableState,
    immutable_state: &ImmutableState,
    p3: &Config,
    session: &mut Session,
    p5: fn(
        &T,
        mutable_state: &mut MutableState,
        immutable_state: &ImmutableState,
        &Config,
        &mut Session,
    ) -> Result<ParseResult, String>,
    p6: fn(
        Id,
        mutable_state: &mut MutableState,
        immutable_state: &mut ImmutableState,
        &ParseResult,
    ),
    p8: fn(Id, Vec<Box<PostponedInit>>) -> PostponedInit,
    p9: bool,
) -> Result<ParseResult, String> {
    session.register_hit("Call: recurse_with_initial_value");
    let mut immutable_state = immutable_state.clone();
    immutable_state
        .carried
        .flow
        .alloc(&mut mutable_state.flow, 1);
    if immutable_state
        .carried
        .flow
        .get(&mut mutable_state.flow, immutable_state.carried.flow.cursor)
        == usize::from(!p9)
    {
        let result = recurse_without_initial_value(
            p1,
            id,
            mutable_state,
            &immutable_state,
            p3,
            session,
            p5,
            p6,
            p8,
            p9,
        );
        if !p9 || result.is_ok() {
            return result;
        } else {
            let cursor = immutable_state.carried.flow.cursor;
            immutable_state.carried.flow = immutable_state
                .carried
                .flow
                .forget_subsequent(&mut mutable_state.flow, cursor)
                .increment(&mut mutable_state.flow, cursor);
        }
    }

    if immutable_state
        .carried
        .flow
        .get(&mut mutable_state.flow, immutable_state.carried.flow.cursor)
        == usize::from(p9)
    {
        return Ok(ParseResult {
            value: p8(id, vec![]),
            carried: immutable_state.carried,
        });
    }

    Err("Invalid flow".to_string())
}
