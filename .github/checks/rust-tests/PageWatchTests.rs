//! Tests of when the user reads that the app does not respond.

use crate::AskedSide::AskedSide;
use crate::MadeUpPage::MadeUpPage;
use crate::PageWatch::Watch;
use std::error::Error;
use std::time::Duration;

/// Watches the page until its end, and returns the seconds at which the user read the message.
fn MessagesOf(page: &MadeUpPage) -> Result<Vec<u64>, Box<dyn Error>> {
    Watch(page, page, || page.NoteRestart())?;
    Ok(page._told.borrow().iter().map(Duration::as_secs).collect())
}

/// The first start on a slow computer takes up to a minute, and gets another one when the user waits.
#[test]
fn AStartGetsAMinuteBeforeTheMessage() -> Result<(), Box<dyn Error>> {
    assert_eq!(MessagesOf(&MadeUpPage::New([59], 65, false))?, []);
    assert_eq!(MessagesOf(&MadeUpPage::New([], 125, false))?, [60, 120]);
    Ok(())
}

/// Once the UI showed, the page has ten seconds for an answer.
#[test]
fn APageThatHangsBringsTheMessageAfterTenSeconds() -> Result<(), Box<dyn Error>> {
    assert_eq!(MessagesOf(&MadeUpPage::New([5], 20, false))?, [17]);
    Ok(())
}

/// A user who waits reads the message again after each further limit without an answer, and not once the page answers.
#[test]
fn AUserWhoWaitsIsAskedAgainUntilThePageAnswers() -> Result<(), Box<dyn Error>> {
    let answers = [5].into_iter().chain((30..100).step_by(2));
    let page = MadeUpPage::New(answers, 100, false);
    assert_eq!(MessagesOf(&page)?, [17, 27]);
    assert!(page._restarts.borrow().is_empty());
    Ok(())
}

/// The seconds at which the host asked the page.
fn QuestionsTo(page: &MadeUpPage) -> Vec<u64> {
    page._asked.borrow().iter().map(Duration::as_secs).collect()
}

/// A page that answers brings no message, also when each second answer is lost. The host goes on to ask it, two seconds
/// after each answer.
#[test]
fn APageThatAnswersBringsNoMessage() -> Result<(), Box<dyn Error>> {
    let page = MadeUpPage::New((3..300).step_by(4), 300, false);
    assert_eq!(MessagesOf(&page)?, []);
    assert!(QuestionsTo(&page).into_iter().skip(1).eq((5..302).step_by(4)));
    assert_eq!(MessagesOf(&MadeUpPage::New((3..300).step_by(8), 300, false))?, []);
    Ok(())
}

/// The host asks every two seconds, also while it waits, because Tauri can hold an answer back until a later one.
#[test]
fn ThePageIsAskedEveryTwoSeconds() -> Result<(), Box<dyn Error>> {
    let page = MadeUpPage::New([], 11, false);
    MessagesOf(&page)?;
    assert_eq!(QuestionsTo(&page), [2, 4, 6, 8, 10]);
    Ok(())
}

/// The app starts again only when the user wants it.
#[test]
fn AUserWhoWantsItGetsANewStart() -> Result<(), Box<dyn Error>> {
    let page = MadeUpPage::New([], 65, true);
    MessagesOf(&page)?;
    assert_eq!(*page._restarts.borrow(), [Duration::from_secs(60)]);
    Ok(())
}

/// A message that cannot be shown ends the watch, and the host learns why.
#[test]
fn AMessageThatCannotBeShownEndsTheWatch() -> Result<(), Box<dyn Error>> {
    let page = MadeUpPage::OutOfReach(AskedSide::User);
    let failure = MessagesOf(&page).err().ok_or("The watch went on.")?;
    assert_eq!(failure.to_string(), "the user is out of reach");
    Ok(())
}

/// A page that cannot be asked ends the watch, and the host learns why.
#[test]
fn APageThatCannotBeAskedEndsTheWatch() -> Result<(), Box<dyn Error>> {
    let page = MadeUpPage::OutOfReach(AskedSide::Page);
    let failure = MessagesOf(&page).err().ok_or("The watch went on.")?;
    assert_eq!(failure.to_string(), "the page is out of reach");
    Ok(())
}