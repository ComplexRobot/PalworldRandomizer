# The limits of the work on a Mac.

# The minutes after which a Mac without a head ends. The coordinator starts on Linux, and of the 6,071 Linux jobs of
# 2026-12-22 and 23 96 % got their machine within 20 minutes.
WAIT_MINUTES = 20

# The minutes after which the test of one pull request ends as failed, without the wait for the browser publication. The
# longest of the 22 green ones of 2026-12-24 took 28 minutes.
TEST_MINUTES = 45

# The minutes for which the test of a pull request waits for the browser publication and downloads it. No other pull
# request can use the Mac meanwhile.
PUBLICATION_MINUTES = 20

# The minutes past both limits after which a test that hangs outside its own processes ends.
SPARE_MINUTES = 4

# The minutes after the start of the job after which no test starts, because GitHub ends the job after 360. The rest
# after a whole test is for the cleaning, the checkout and the uploads.
LAST_START_MINUTES = 340 - TEST_MINUTES - PUBLICATION_MINUTES