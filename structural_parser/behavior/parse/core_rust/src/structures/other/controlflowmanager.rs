use std::cmp::{max, min};

use pyo3::prelude::*;

#[pyclass]
#[derive(PartialEq, Eq, Clone, Debug)]
pub struct ControlFlowManager {
    pub(crate) history: Vec<usize>,
    pub(crate) cursor: usize,
    head: usize,
}

impl ControlFlowManager {
    pub(crate) fn new() -> Self {
        ControlFlowManager {
            history: Vec::new(),
            cursor: 0,
            head: 0,
        }
    }
    pub(crate) fn alloc(&self, p0: usize) -> Self {
        let mut self_new = self.clone();
        if self_new.cursor == self_new.head {
            self_new.history.push(0);
            self_new.head += 1;
        }
        self_new.cursor += 1;
        assert!(0 <= self_new.cursor);
        assert!(self_new.cursor <= self_new.head);
        assert!(self_new.head <= self_new.history.len());
        return self_new;
    }

    pub(crate) fn get(&self, p0: usize) -> usize {
        assert!(p0 >= self.cursor);
        return self.history[p0 - 1];
    }

    fn set(&self, p0: usize, p1: usize) -> Self {
        assert!(p1 >= self.cursor);
        let mut self_new = self.clone();
        self_new.history[p1 - 1] = p0;
        return self_new;
    }

    pub(crate) fn increment(&self, p0: usize) -> Self {
        return self.set(self.get(p0) + 1, p0);
    }

    pub(crate) fn backtrack(&self, p0: usize) -> Self {
        let mut self_new = self.clone();
        self_new.cursor -= p0;
        assert!(0 <= self_new.cursor);
        return self_new;
    }

    pub(crate) fn backtracking(&self) -> bool {
        return self.cursor != self.head;
    }
    pub(crate) fn backtrack_to_cursor(&self, p0: usize) -> Self {
        let mut self_new = self.clone();
        self_new.cursor = p0;
        return self_new;
    }

    pub(crate) fn forget_subsequent(&self, p0: usize) -> Self {
        assert!(p0 >= self.cursor);
        let mut self_new = self.clone();
        self_new.history.truncate(p0);
        self_new.head = min(self_new.head, p0);
        return self_new;
    }

    pub(crate) fn has_prescribed_future(&self) -> bool {
        return self.head > self.cursor;
    }
}
