use std::cmp::{max, min};

use pyo3::prelude::*;

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct ControlFlowManagerMutableState {
    pub(crate) history: Vec<usize>,
}

impl ControlFlowManagerMutableState {
    pub(crate) fn new() -> Self {
        ControlFlowManagerMutableState { history: Vec::new() }
    }

}

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct ControlFlowManagerImmutableState {
    pub(crate) cursor: usize,
    head: usize,
}

impl ControlFlowManagerImmutableState {
    pub(crate) fn new() -> Self {
        ControlFlowManagerImmutableState {
            cursor: 0,
            head: 0,
        }
    }

    pub(crate) fn alloc(&mut self, mutable_state: &mut ControlFlowManagerMutableState, p0: usize) -> &mut Self {
        if self.cursor == self.head {
            mutable_state.history.push(0);
            self.head += 1;
        }
        self.cursor += 1;
        assert!(0 <= self.cursor);
        assert!(self.cursor <= self.head);
        assert!(self.head <= mutable_state.history.len());
        return self;
    }

    pub(crate) fn get(&self, mutable_state: &mut ControlFlowManagerMutableState, p0: usize) -> usize {
        assert!(p0 >= self.cursor);
        return mutable_state.history[p0 - 1];
    }

    fn set(mut self, mutable_state: &mut ControlFlowManagerMutableState, p0: usize, p1: usize) -> ControlFlowManagerImmutableState {
        assert!(p1 >= self.cursor);
        mutable_state.history[p1 - 1] = p0;
        return self;
    }

    pub(crate) fn increment(mut self, mutable_state: &mut ControlFlowManagerMutableState, p0: usize) -> ControlFlowManagerImmutableState {
        assert!(p0 >= self.cursor);
        let cursor = self.get(mutable_state, p0);
        return self.set(mutable_state, cursor + 1, p0);
    }

    pub(crate) fn backtrack(mut self, p0: usize) -> ControlFlowManagerImmutableState {
        self.cursor -= p0;
        assert!(0 <= self.cursor);
        return self;
    }

    pub(crate) fn backtracking(&self) -> bool {
        return self.cursor != self.head;
    }
    pub(crate) fn backtrack_to_cursor(mut self, p0: usize) -> ControlFlowManagerImmutableState {
        self.cursor = p0;
        return self;
    }

    pub(crate) fn forget_subsequent(mut self, mutable_state: &mut ControlFlowManagerMutableState, p0: usize) -> ControlFlowManagerImmutableState {
        assert!(p0 >= self.cursor);
        mutable_state.history.truncate(p0);
        self.head = min(self.head, p0);
        return self;
    }

    pub(crate) fn has_prescribed_future(&self) -> bool {
        return self.head > self.cursor;
    }
}
