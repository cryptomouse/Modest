target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.2.0"

%Unit = type i1
%Bool = type i1
%Byte = type i8
%Word8 = type i8
%Word16 = type i16
%Word32 = type i32
%Word64 = type i64
%Word128 = type i128
%Char8 = type i8
%Char16 = type i16
%Char32 = type i32
%Int8 = type i8
%Int16 = type i16
%Int32 = type i32
%Int64 = type i64
%Int128 = type i128
%Nat8 = type i8
%Nat16 = type i16
%Nat32 = type i32
%Nat64 = type i64
%Nat128 = type i128
%Float16 = type half
%Float32 = type float
%Float64 = type double
%Fixed32 = type i32
%Fixed64 = type i64
%Size = type i64
%Str8 = type [0 x %Char8]
%Str16 = type [0 x %Char16]
%Str32 = type [0 x %Char32]
%__VA_List = type ptr

declare void @llvm.memcpy.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memmove.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memset.p0.i32(ptr, i8, i32, i1)
declare ptr @llvm.stacksave()
declare void @llvm.stackrestore(ptr)

%CPU.Word = type i64
define weak i1 @memeq(ptr %mem0, ptr %mem1, i64 %len) {
	%words = udiv i64 %len, 8
	%i = alloca i64
	store i64 0, ptr %i
	br label %again_1
again_1:
	%w = load i64, ptr %i
	%w.more = icmp ult i64 %w, %words
	br i1 %w.more, label %body_1, label %break_1
body_1:
	%w.pa = getelementptr inbounds [0 x %CPU.Word], ptr %mem0, i32 0, i64 %w
	%w.a = load %CPU.Word, ptr %w.pa
	%w.pb = getelementptr inbounds [0 x %CPU.Word], ptr %mem1, i32 0, i64 %w
	%w.b = load %CPU.Word, ptr %w.pb
	%w.ne = icmp ne %CPU.Word %w.a, %w.b
	br i1 %w.ne, label %ne, label %next_1
next_1:
	%w.next = add i64 %w, 1
	store i64 %w.next, ptr %i
	br label %again_1
break_1:
	%rest = urem i64 %len, 8
	%tail0 = getelementptr inbounds [0 x %CPU.Word], ptr %mem0, i32 0, i64 %words
	%tail1 = getelementptr inbounds [0 x %CPU.Word], ptr %mem1, i32 0, i64 %words
	store i64 0, ptr %i
	br label %again_2
again_2:
	%j = load i64, ptr %i
	%j.more = icmp ult i64 %j, %rest
	br i1 %j.more, label %body_2, label %eq
body_2:
	%j.pa = getelementptr inbounds [0 x i8], ptr %tail0, i32 0, i64 %j
	%j.a = load i8, ptr %j.pa
	%j.pb = getelementptr inbounds [0 x i8], ptr %tail1, i32 0, i64 %j
	%j.b = load i8, ptr %j.pb
	%j.ne = icmp ne i8 %j.a, %j.b
	br i1 %j.ne, label %ne, label %next_2
next_2:
	%j.next = add i64 %j, 1
	store i64 %j.next, ptr %i
	br label %again_2
eq:
	ret i1 1
ne:
	ret i1 0
}


; MODULE: fsm

; -- print includes --
; from included assert
declare void @assert(%Bool %cond)
; from included ctypes64
%Str = type %Str8
%Char = type %Char8
%ConstChar = type %Char
%SignedChar = type %Int8
%UnsignedChar = type %Nat8
%Short = type %Int16
%UnsignedShort = type %Nat16
%Int = type %Int32
%UnsignedInt = type %Nat32
%LongInt = type %Int64
%UnsignedLongInt = type %Nat64
%Long = type %Int64
%UnsignedLong = type %Nat64
%LongLong = type %Int64
%UnsignedLongLong = type %Nat64
%LongLongInt = type %Int64
%UnsignedLongLongInt = type %Nat64
%Float = type %Float32
%Double = type %Float64
%LongDouble = type %Float64
%SizeT = type %UnsignedLongInt
%SSizeT = type %LongInt
%IntPtrT = type %Nat64
%PtrDiffT = type %Int64
%OffT = type %Int64
%USecondsT = type %Nat32
%PIDT = type %Int32
%UIDT = type %Nat32
%GIDT = type %Nat32
; from included stdio
%FILE = type opaque
%FposT = type %Nat8
%CharStr = type %Str
%ConstCharStr = type %CharStr
declare %Int @fclose(ptr %f)
declare %Int @feof(ptr %f)
declare %Int @ferror(ptr %f)
declare %Int @fflush(ptr %f)
declare %Int @fgetpos(ptr %f, ptr %pos)
declare ptr @fopen(ptr %fname, ptr %mode)
declare %SizeT @fread(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare %SizeT @fwrite(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare ptr @freopen(ptr %fname, ptr %mode, ptr %f)
declare %Int @fseek(ptr %f, %LongInt %offset, %Int %whence)
declare %Int @fsetpos(ptr %f, ptr %pos)
declare %LongInt @ftell(ptr %f)
declare %Int @remove(ptr %fname)
declare %Int @rename(ptr %old_filename, ptr %new_filename)
declare void @rewind(ptr %f)
declare void @setbuf(ptr %f, ptr %buf)
declare %Int @setvbuf(ptr %f, ptr %buf, %Int %mode, %SizeT %size)
declare ptr @tmpfile()
declare ptr @tmpnam(ptr %str)
declare %Int @printf(ptr %str, ...)
declare %Int @scanf(ptr %str, ...)
declare %Int @fprintf(ptr %f, ptr %format, ...)
declare %Int @fscanf(ptr %f, ptr %format, ...)
declare %Int @sscanf(ptr %buf, ptr %format, ...)
declare %Int @sprintf(ptr %buf, ptr %format, ...)
declare %Int @snprintf(ptr %buf, %SizeT %size, ptr %format, ...)
declare %Int @vfprintf(ptr %f, ptr %format, %__VA_List %args)
declare %Int @vprintf(ptr %format, %__VA_List %args)
declare %Int @vsprintf(ptr %str, ptr %format, %__VA_List %args)
declare %Int @vsnprintf(ptr %str, %SizeT %n, ptr %format, %__VA_List %args)
declare %Int @__vsnprintf_chk(ptr %dest, %SizeT %len, %Int %flags, %SizeT %dstlen, ptr %format, %__VA_List %arg)
declare %Int @fgetc(ptr %f)
declare %Int @fputc(%Int %char, ptr %f)
declare ptr @fgets(ptr %str, %Int %n, ptr %f)
declare %Int @fputs(ptr %str, ptr %f)
declare %Int @getc(ptr %f)
declare %Int @getchar()
declare %Int @putc(%Int %char, ptr %f)
declare %Int @putchar(%Int %char)
declare %Int @puts(ptr %str)
declare %Int @ungetc(%Int %char, ptr %f)
declare void @perror(ptr %str)
; -- end print includes --
; -- print imports 'fsm' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'fsm' --
; -- strings --
@.str1 = private constant [52 x i8] [i8 91, i8 37, i8 115, i8 93, i8 32, i8 102, i8 115, i8 109, i8 32, i8 116, i8 105, i8 109, i8 101, i8 111, i8 117, i8 116, i8 32, i8 40, i8 37, i8 117, i8 41, i8 32, i8 111, i8 99, i8 99, i8 117, i8 114, i8 101, i8 100, i8 44, i8 32, i8 115, i8 119, i8 105, i8 116, i8 99, i8 104, i8 95, i8 116, i8 111, i8 95, i8 115, i8 116, i8 97, i8 103, i8 101, i8 40, i8 37, i8 100, i8 41, i8 10, i8 0]
@.str2 = private constant [23 x i8] [i8 91, i8 37, i8 115, i8 93, i8 32, i8 35, i8 37, i8 115, i8 95, i8 37, i8 117, i8 32, i8 45, i8 62, i8 32, i8 35, i8 37, i8 115, i8 95, i8 37, i8 117, i8 10, i8 0]
@.str3 = private constant [7 x i8] [i8 60, i8 110, i8 117, i8 108, i8 108, i8 62, i8 0]
; -- endstrings --
%fsm_StageId = type %Word16
%fsm_ComplexState = type {
	ptr,
	%fsm_StageId
}

%fsm_StateServiceRoutine = type %fsm_ComplexState (%fsm_ComplexState, ptr)
%fsm_StateDesc = type {
	ptr,
	%Nat16,
	ptr
}

%fsm_FSM = type {
	ptr,
	%fsm_ComplexState,
	%fsm_ComplexState,
	ptr,
	%Nat32,
	%Bool
}

define void @fsm_init(ptr %self, ptr %id, ptr %initState, ptr %payload) {
	%1 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 0
	store ptr %id, ptr %1
	%2 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %2, i8 0, %Nat32 16, i1 0)
	%3 = getelementptr %fsm_ComplexState, ptr %2, %Int32 0, %Int32 0
	store ptr %initState, ptr %3
	%4 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 2
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %4, i8 0, %Nat32 16, i1 0)
	%5 = getelementptr %fsm_ComplexState, ptr %4, %Int32 0, %Int32 0
	store ptr %initState, ptr %5
	%6 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 3
	store ptr %payload, ptr %6
	%7 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	store %Nat32 0, ptr %7
	%8 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 5
	store %Bool 0, ptr %8
	ret void
}

define void @fsm_task(ptr %self) {
	%state = alloca %fsm_ComplexState
	%next_state = alloca %fsm_ComplexState
; if_0
	%1 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 5
	%2 = load %Bool, ptr %1
	br %Bool %2, label %3, label %13
3:
	; then_0
	%4 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 5
	store %Bool 0, ptr %4
	%5 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 2
	%6 = call %fsm_ComplexState @fsm_cmdNextStage(ptr %self)
	store %fsm_ComplexState %6, ptr %5
	%7 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 0
	%8 = load ptr, ptr %7
	%9 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 2, %Int32 1
	%10 = load %fsm_StageId, ptr %9
	%11 = zext %fsm_StageId %10 to %Int32
	%12 = call %Int (ptr, ...) @printf(ptr @.str1, ptr %8, %Nat32 0, %Int32 %11)
	br label %13
13:
	; endif_0
; if_1
	%14 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 2
	%15 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	%16 = call i1 @__eq.rec.0(ptr %14, ptr %15)
	%17 = icmp eq %Bool %16, 0
	br %Bool %17, label %18, label %40
18:
	; then_1
	%19 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %state, ptr %19, %Nat32 16, i1 0)
	%20 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 2
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %next_state, ptr %20, %Nat32 16, i1 0)
	%21 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 0
	%22 = load ptr, ptr %21
	%23 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 0
	%24 = load ptr, ptr %23
	%25 = getelementptr %fsm_StateDesc, ptr %24, %Int32 0, %Int32 0
	%26 = load ptr, ptr %25
	%27 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%28 = load %fsm_StageId, ptr %27
	%29 = zext %fsm_StageId %28 to %Int32
	%30 = getelementptr %fsm_ComplexState, ptr %next_state, %Int32 0, %Int32 0
	%31 = load ptr, ptr %30
	%32 = getelementptr %fsm_StateDesc, ptr %31, %Int32 0, %Int32 0
	%33 = load ptr, ptr %32
	%34 = getelementptr %fsm_ComplexState, ptr %next_state, %Int32 0, %Int32 1
	%35 = load %fsm_StageId, ptr %34
	%36 = zext %fsm_StageId %35 to %Int32
	%37 = call %Int (ptr, ...) @printf(ptr @.str2, ptr %22, ptr %26, %Int32 %29, ptr %33, %Int32 %36)
	%38 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	%39 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 2
	call void (ptr, ptr, i32, i1) @llvm.memmove.p0.p0.i32(ptr %38, ptr %39, %Nat32 16, i1 0)
	br label %40
40:
	; endif_1
	%41 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1, %Int32 0
	%42 = load ptr, ptr %41
	%43 = getelementptr %fsm_StateDesc, ptr %42, %Int32 0, %Int32 2
	%44 = load ptr, ptr %43
	%45 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 2
	%46 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	%47 = load %fsm_ComplexState, ptr %46
	%48 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 3
	%49 = load ptr, ptr %48
	%50 = call %fsm_ComplexState %44(%fsm_ComplexState %47, ptr %49)
	store %fsm_ComplexState %50, ptr %45
	ret void
}

define void @fsm_tick(ptr %self) {
; if_0
	%1 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	%2 = load %Nat32, ptr %1
	%3 = icmp ugt %Nat32 %2, 0
	br %Bool %3, label %4, label %14
4:
	; then_0
	%5 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	%6 = load %Nat32, ptr %5
	%7 = sub %Nat32 %6, 1
	store %Nat32 %7, ptr %5
; if_1
	%8 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	%9 = load %Nat32, ptr %8
	%10 = icmp eq %Nat32 %9, 0
	br %Bool %10, label %11, label %13
11:
	; then_1
	%12 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 5
	store %Bool 1, ptr %12
	br label %13
13:
	; endif_1
	br label %14
14:
	; endif_0
	ret void
}

define %fsm_ComplexState @fsm_cmdSwitchState(ptr %self, ptr %state) {
	%1 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	store %Nat32 0, ptr %1
	%2 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 5
	store %Bool 0, ptr %2
	%3 = insertvalue %fsm_ComplexState zeroinitializer, ptr %state, 0
	ret %fsm_ComplexState %3
}

define %fsm_ComplexState @fsm_cmdSwitchStage(ptr %self, %Word16 %stage) {
	%newState = alloca %fsm_ComplexState, align 8
	%1 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	store %Nat32 0, ptr %1
	%2 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 5
	store %Bool 0, ptr %2
	%3 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %newState, ptr %3, %Nat32 16, i1 0)
	%4 = getelementptr %fsm_ComplexState, ptr %newState, %Int32 0, %Int32 1
	%5 = bitcast %Word16 %stage to %fsm_StageId
	store %fsm_StageId %5, ptr %4
	%6 = load %fsm_ComplexState, ptr %newState
	ret %fsm_ComplexState %6
}

define %fsm_ComplexState @fsm_cmdNextStage(ptr %self) {
	%state = alloca %fsm_ComplexState
	%newState = alloca %fsm_ComplexState, align 8
	%1 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	store %Nat32 0, ptr %1
	%2 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 5
	store %Bool 0, ptr %2
	%3 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %state, ptr %3, %Nat32 16, i1 0)
	%4 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%5 = load %fsm_StageId, ptr %4
	%6 = bitcast %fsm_StageId %5 to %Nat16
	%7 = add %Nat16 %6, 1
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %newState, ptr %state, %Nat32 16, i1 0)
	%8 = getelementptr %fsm_ComplexState, ptr %newState, %Int32 0, %Int32 1
	%9 = bitcast %Nat16 %7 to %fsm_StageId
	store %fsm_StageId %9, ptr %8
	%10 = load %fsm_ComplexState, ptr %newState
	ret %fsm_ComplexState %10
}

define %fsm_ComplexState @fsm_cmdNextStageLimited(ptr %self, %Nat32 %t) {
	%state = alloca %fsm_ComplexState
	%newState = alloca %fsm_ComplexState, align 8
	%1 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 4
	store %Nat32 %t, ptr %1
	%2 = getelementptr %fsm_FSM, ptr %self, %Int32 0, %Int32 1
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %state, ptr %2, %Nat32 16, i1 0)
	%3 = getelementptr %fsm_ComplexState, ptr %state, %Int32 0, %Int32 1
	%4 = load %fsm_StageId, ptr %3
	%5 = bitcast %fsm_StageId %4 to %Nat16
	%6 = add %Nat16 %5, 1
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %newState, ptr %state, %Nat32 16, i1 0)
	%7 = getelementptr %fsm_ComplexState, ptr %newState, %Int32 0, %Int32 1
	%8 = bitcast %Nat16 %6 to %fsm_StageId
	store %fsm_StageId %8, ptr %7
	%9 = load %fsm_ComplexState, ptr %newState
	ret %fsm_ComplexState %9
}

define %fsm_ComplexState @fsm_getComplexState(ptr %__fsm) {
	%fsm = alloca %fsm_FSM
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %fsm, ptr %__fsm, %Nat32 56, i1 0)
	%1 = getelementptr %fsm_FSM, ptr %fsm, %Int32 0, %Int32 1
	%2 = load %fsm_ComplexState, ptr %1
	ret %fsm_ComplexState %2
}

define ptr @fsm_getState(ptr %__fsm) {
	%fsm = alloca %fsm_FSM
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %fsm, ptr %__fsm, %Nat32 56, i1 0)
	%1 = getelementptr %fsm_FSM, ptr %fsm, %Int32 0, %Int32 1, %Int32 0
	%2 = load ptr, ptr %1
	ret ptr %2
}

define %fsm_StageId @fsm_getStage(ptr %__fsm) {
	%fsm = alloca %fsm_FSM
	call void (ptr, ptr, i32, i1) @llvm.memcpy.p0.p0.i32(ptr %fsm, ptr %__fsm, %Nat32 56, i1 0)
	%1 = getelementptr %fsm_FSM, ptr %fsm, %Int32 0, %Int32 1, %Int32 1
	%2 = load %fsm_StageId, ptr %1
	ret %fsm_StageId %2
}

define ptr @fsm_getStateName(ptr %fsm) {
; if_0
	%1 = getelementptr %fsm_FSM, ptr %fsm, %Int32 0, %Int32 1, %Int32 0
	%2 = load ptr, ptr %1
	%3 = icmp eq ptr %2, null
	br %Bool %3, label %4, label %6
4:
	; then_0
	ret ptr @.str3
5:
	br label %6
6:
	; endif_0
	%7 = getelementptr %fsm_FSM, ptr %fsm, %Int32 0, %Int32 1, %Int32 0
	%8 = load ptr, ptr %7
	%9 = getelementptr %fsm_StateDesc, ptr %8, %Int32 0, %Int32 0
	%10 = load ptr, ptr %9
	ret ptr %10
}

define internal i1 @__eq.rec.0(ptr %a, ptr %b) {
	; entry
	%1 = getelementptr %fsm_ComplexState, ptr %a, i32 0, i32 0
	%2 = getelementptr %fsm_ComplexState, ptr %b, i32 0, i32 0
	%3 = load ptr, ptr %1
	%4 = load ptr, ptr %2
	%5 = icmp eq ptr %3, %4
	br %Bool %5, label %6, label %13
6:
	; field_0
	%7 = getelementptr %fsm_ComplexState, ptr %a, i32 0, i32 1
	%8 = getelementptr %fsm_ComplexState, ptr %b, i32 0, i32 1
	%9 = load %fsm_StageId, ptr %7
	%10 = load %fsm_StageId, ptr %8
	%11 = icmp eq %fsm_StageId %9, %10
	br %Bool %11, label %12, label %13
12:
	; field_1
	ret i1 1
13:
	; ne
	ret i1 0
}
