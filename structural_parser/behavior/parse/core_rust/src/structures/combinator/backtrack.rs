use crate::base_traits::{Combinator, Id};
use crate::other::config::Config;
use crate::other::parseresult::ParseResult;
use crate::other::postponed_init::PostponedInit;
use crate::other::session::Session;
use crate::other::state::{ImmutableState, MutableState};

pub fn persist_until_all_satisfied<ParseFn, StateStepFn, CombineResultValuesFn>(
    mutable_state: &mut MutableState,
    immutable_state: &ImmutableState,
    config: &Config,
    session: &mut Session,
    mut parse_fns: Vec<ParseFn>,
    state_step: StateStepFn,
    combine_result_values: CombineResultValuesFn,
) -> Result<ParseResult, String>
where
    ParseFn: FnMut(
        &mut MutableState,
        &ImmutableState,
        &Config,
        &mut Session,
    ) -> Result<ParseResult, String>,
    StateStepFn: Fn(&mut ImmutableState, &ParseResult),
    CombineResultValuesFn: Fn(Vec<PostponedInit>) -> PostponedInit,
{
    let mut immutable_state = immutable_state.clone();
    let mut continuation_stack = vec![];
    let mut result_values = vec![];
    let mut i = 0;

    loop {
        let result = parse_fns[i](mutable_state, &immutable_state, config, session);

        if let Ok(parse_result) = result {
            if immutable_state.carried.flow.cursor != parse_result.carried.flow.cursor {
                continuation_stack.push((
                    i,
                    immutable_state.carried.string_match_state.clone(),
                    immutable_state.carried.flow.cursor,
                    parse_result.carried.flow.cursor,
                ));
            }

            state_step(&mut immutable_state, &parse_result);
            result_values.push(parse_result.value);

            i += 1;

            if i == parse_fns.len() {
                return Ok(ParseResult {
                    value: combine_result_values(result_values),
                    carried: parse_result.carried,
                });
            }
        } else {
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

pub fn recurse_without_initial_value<ParseFn, StateStepFn, CombineResultValuesFn>(
    mutable_state: &mut MutableState,
    immutable_state: &ImmutableState,
    mut parse: ParseFn,
    state_step: StateStepFn,
    combine_result_values: &CombineResultValuesFn,
    greedy: bool,
) -> Result<ParseResult, String>
where
    ParseFn: FnMut(&mut MutableState, &ImmutableState) -> Result<ParseResult, String>,
    StateStepFn: Fn(&mut ImmutableState, &ParseResult),
    CombineResultValuesFn: Fn(Vec<Box<PostponedInit>>) -> PostponedInit,
{
    let mut continuation_stack: Vec<(ImmutableState, usize)> = vec![];
    let mut result_values: Vec<Box<PostponedInit>> = vec![];
    let mut immutable_state = immutable_state.clone();

    loop {
        immutable_state
            .carried
            .flow
            .alloc(&mut mutable_state.flow, 1);

        if immutable_state
            .carried
            .flow
            .get(&mut mutable_state.flow, immutable_state.carried.flow.cursor)
            >= 2
        {
            if !continuation_stack.is_empty() {
                let (state_prev, flow_cursor_after) = continuation_stack.pop().unwrap();
                let flow_cursor_before = state_prev.carried.flow.cursor;
                let mut state_prev = state_prev;
                state_prev.carried.flow = immutable_state
                    .carried
                    .flow
                    .backtrack_to_cursor(flow_cursor_before)
                    .backtrack(1)
                    .forget_subsequent(&mut mutable_state.flow, flow_cursor_after);
                immutable_state = state_prev;
                if greedy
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

        let result = parse(mutable_state, &immutable_state);

        if result.is_ok() {
            let mut parse_result = result.unwrap();
            if greedy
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
                if parse_result
                    .carried
                    .flow
                    .get(&mut mutable_state.flow, cursor)
                    >= 2
                {
                    continue;
                }
            }

            if immutable_state
                .carried
                .flow
                .get(&mut mutable_state.flow, immutable_state.carried.flow.cursor)
                == usize::from(greedy)
            {
                result_values.push(Box::from(parse_result.value));
                return Ok(ParseResult {
                    value: combine_result_values(result_values),
                    carried: parse_result.carried,
                });
            } else {
                continuation_stack
                    .push((immutable_state.clone(), parse_result.carried.flow.cursor));
                state_step(&mut immutable_state, &parse_result);
                result_values.push(Box::from(parse_result.value));
            }
            continue;
        }

        if immutable_state.carried.flow.has_prescribed_future() {
            let cursor = immutable_state.carried.flow.cursor;
            immutable_state.carried.flow = immutable_state
                .carried
                .flow
                .forget_subsequent(&mut mutable_state.flow, cursor)
                .increment(&mut mutable_state.flow, cursor)
                .backtrack(1);
        } else if !continuation_stack.is_empty() {
            let (state_prev, flow_cursor_after) = continuation_stack.pop().unwrap();
            let flow_cursor_before = state_prev.carried.flow.cursor;
            let mut state_prev = state_prev;
            state_prev.carried.flow = immutable_state
                .carried
                .flow
                .backtrack_to_cursor(flow_cursor_before)
                .backtrack(1)
                .forget_subsequent(&mut mutable_state.flow, flow_cursor_after);
            immutable_state = state_prev;
            if greedy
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

pub fn recurse_with_initial_value<ParseFn, StateStepFn, CombineResultValuesFn>(
    mutable_state: &mut MutableState,
    immutable_state: &ImmutableState,
    parse: ParseFn,
    state_step: StateStepFn,
    combine_result_values: &CombineResultValuesFn,
    greedy: bool,
) -> Result<ParseResult, String>
where
    ParseFn: FnMut(&mut MutableState, &ImmutableState) -> Result<ParseResult, String>,
    StateStepFn: Fn(&mut ImmutableState, &ParseResult),
    CombineResultValuesFn: Fn(Vec<Box<PostponedInit>>) -> PostponedInit,
{
    let mut immutable_state = immutable_state.clone();
    immutable_state
        .carried
        .flow
        .alloc(&mut mutable_state.flow, 1);
    if immutable_state
        .carried
        .flow
        .get(&mut mutable_state.flow, immutable_state.carried.flow.cursor)
        == usize::from(!greedy)
    {
        let result = recurse_without_initial_value(
            mutable_state,
            &immutable_state,
            parse,
            state_step,
            combine_result_values,
            greedy,
        );
        if !greedy || result.is_ok() {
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
        == usize::from(greedy)
    {
        return Ok(ParseResult {
            value: combine_result_values(vec![]),
            carried: immutable_state.carried,
        });
    }

    Err("Invalid flow".to_string())
}
