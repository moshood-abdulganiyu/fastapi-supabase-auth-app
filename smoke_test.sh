#!/usr/bin/env bash
BASE=http://127.0.0.1:8000
EMAIL="smoke$(date +%s)@example.com"
PASS="secret12345"
NEWPASS="newsecret123"
JAR=cookies.txt
rm -f "$JAR"

code() { curl -s -o /dev/null -w "%{http_code}" "$@"; }
check() {
  if [ "$2" = "$3" ]; then echo "PASS  $1"; else echo "FAIL  $1 (expected $2, got $3)"; fi
}

check "1  signup new email"           303 "$(code -X POST $BASE/signup -d first_name=Ada -d last_name=Obi -d email=$EMAIL -d password=$PASS)"
check "2  signup duplicate email"     400 "$(code -X POST $BASE/signup -d first_name=Ada -d last_name=Obi -d email=$EMAIL -d password=$PASS)"
check "   signup short password"      400 "$(code -X POST $BASE/signup -d first_name=Ada -d last_name=Obi -d email=x$EMAIL -d password=short)"
check "5  profile while logged out"   303 "$(code $BASE/profile)"
check "4  login wrong password"       400 "$(code -X POST $BASE/login -d email=$EMAIL -d password=wrongpass1)"
check "3  login correct password"     303 "$(code -c $JAR -X POST $BASE/login -d email=$EMAIL -d password=$PASS)"
check "   profile while logged in"    200 "$(code -b $JAR $BASE/profile)"
check "6  profile update (valid)"     200 "$(code -b $JAR -X POST $BASE/profile -d first_name=Ada -d last_name=Obi -d headline=Tester -d age=22 -d cgpa=3.75 -d date_of_birth=2004-05-17 -d open_to_opportunities=on -d 'skills=python, sql')"
check "7a invalid age"                400 "$(code -b $JAR -X POST $BASE/profile -d first_name=Ada -d last_name=Obi -d age=-5)"
check "7b invalid cgpa"               400 "$(code -b $JAR -X POST $BASE/profile -d first_name=Ada -d last_name=Obi -d cgpa=9)"
check "7c invalid date"               400 "$(code -b $JAR -X POST $BASE/profile -d first_name=Ada -d last_name=Obi -d date_of_birth=notadate)"
check "8  change pw, wrong old"       400 "$(code -b $JAR -X POST $BASE/change-password -d old_password=wrongpass1 -d new_password=$NEWPASS -d confirm_password=$NEWPASS)"
check "9  change pw, mismatch"        400 "$(code -b $JAR -X POST $BASE/change-password -d old_password=$PASS -d new_password=$NEWPASS -d confirm_password=different123)"
check "10a change pw, correct"        200 "$(code -b $JAR -X POST $BASE/change-password -d old_password=$PASS -d new_password=$NEWPASS -d confirm_password=$NEWPASS)"
check "11a logout"                    303 "$(code -b $JAR -c $JAR $BASE/logout)"
check "11b profile after logout"      303 "$(code -b $JAR $BASE/profile)"
check "10b old password now fails"    400 "$(code -X POST $BASE/login -d email=$EMAIL -d password=$PASS)"
check "10c new password works"        303 "$(code -X POST $BASE/login -d email=$EMAIL -d password=$NEWPASS)"

rm -f "$JAR"
echo "Done. Delete the test account $EMAIL in Supabase > Authentication > Users."