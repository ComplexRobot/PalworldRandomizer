//! A page whose answers a test plans, on a clock that waits for nothing.

use crate::IQuestion::IQuestion;
use crate::IWatchedPage::IWatchedPage;
use std::cell::{Cell, RefCell};
use std::error::Error;
use std::sync::mpsc::RecvTimeoutError;
use std::time::Duration;

/// A page that the app watches from the start of the clock on, and the user in front of it.
pub(crate) struct MadeUpPage {
    /// The time of each answer, from the first to the last.
    _answers: RefCell<Vec<Duration>>,

    /// The time at which the app stops listening.
    _end: Duration,

    /// Whether the user wants the app to start again.
    _wantsRestart: bool,

    /// Whether the question to the user fails.
    _isUserOutOfReach: bool,

    /// Whether the question to the page fails.
    _isPageOutOfReach: bool,

    /// The present time.
    _now: Cell<Duration>,

    /// The time of each question to the page.
    pub(crate) _asked: RefCell<Vec<Duration>>,

    /// The time of each message to the user.
    pub(crate) _told: RefCell<Vec<Duration>>,

    /// The time of each new start of the app.
    pub(crate) _restarts: RefCell<Vec<Duration>>,
}

impl MadeUpPage {
    /// A page that answers at the times in seconds, and an app that listens until the end.
    pub(crate) fn New(answers: impl IntoIterator<Item = u64>, end: u64, wantsRestart: bool) -> Self {
        Self {
            _answers: RefCell::new(answers.into_iter().map(Duration::from_secs).collect()),
            _end: Duration::from_secs(end),
            _wantsRestart: wantsRestart,
            _isUserOutOfReach: false,
            _isPageOutOfReach: false,
            _now: Cell::new(Duration::ZERO),
            _asked: RefCell::default(),
            _told: RefCell::default(),
            _restarts: RefCell::default(),
        }
    }

    /// A page that never answers, where the question to the user or the one to the page fails.
    pub(crate) fn OutOfReach(isUserOutOfReach: bool, isPageOutOfReach: bool) -> Self {
        Self {
            _isUserOutOfReach: isUserOutOfReach,
            _isPageOutOfReach: isPageOutOfReach,
            ..Self::New([], 65, false)
        }
    }

    /// Notes the time of a new start of the app.
    pub(crate) fn NoteRestart(&self) {
        self._restarts.borrow_mut().push(self._now.get());
    }
}

impl IWatchedPage for MadeUpPage {
    /// Notes the time, or fails as planned.
    fn Ask(&self) -> Result<(), Box<dyn Error>> {
        if self._isPageOutOfReach {
            return Err("the page is out of reach".into());
        }

        self._asked.borrow_mut().push(self._now.get());
        Ok(())
    }

    /// Goes to the time of the next answer or to the end of the wait.
    fn WaitForAnswer(&self, time: Duration) -> Result<(), RecvTimeoutError> {
        let limit = self._now.get() + time;
        let mut answers = self._answers.borrow_mut();

        if let Some(next) = answers.first().copied().filter(|next| *next <= limit) {
            self._now.set(next.max(self._now.get()));
            answers.remove(0);
            return Ok(());
        }

        self._now.set(limit);
        Err(if limit < self._end {
            RecvTimeoutError::Timeout
        } else {
            RecvTimeoutError::Disconnected
        })
    }

    /// Goes to the end of the time.
    fn Rest(&self, time: Duration) {
        let end = self._now.get() + time;
        self._now.set(end);
        self._answers.borrow_mut().retain(|answer| *answer > end);
    }
}

impl IQuestion for MadeUpPage {
    /// Notes the time, and answers or fails as planned. The buttons have to fit the text.
    fn Ask(&self, text: &str, yes: &str, no: &str) -> Result<bool, Box<dyn Error>> {
        assert!(text.contains("does not respond"));
        assert_eq!([yes, no], ["Restart", "Wait"]);

        if self._isUserOutOfReach {
            return Err("the user is out of reach".into());
        }

        self._told.borrow_mut().push(self._now.get());
        Ok(self._wantsRestart)
    }
}