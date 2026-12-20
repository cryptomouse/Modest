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

; MODULE: queue

; -- print includes --
; -- end print includes --
; -- print imports 'queue' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'queue' --
; -- strings --
; -- endstrings --
%queue_Queue = type {
	%Nat32,
	%Nat32,
	%Nat32,
	%Nat32
}

define zeroext %Bool @queue_init(ptr %q, %Nat32 %capacity) {
; if_0
	%1 = icmp eq %Nat32 %capacity, 0
	br %Bool %1, label %2, label %4
2:
	; then_0
	ret %Bool 0
3:
	br label %4
4:
	; endif_0
	call void @queue_deinit(ptr %q)
	%5 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	store %Nat32 %capacity, ptr %5
	ret %Bool 1
}

define void @queue_deinit(ptr %q) {
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %q, i8 0, %Nat32 16, i1 0)
	ret void
}

define void @queue_clear(ptr %q) {
	%1 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	%2 = load %Nat32, ptr %1
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %q, i8 0, %Nat32 16, i1 0)
	%3 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	store %Nat32 %2, ptr %3
	ret void
}

define %Nat32 @queue_capacity(ptr %q) {
	%1 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	%2 = load %Nat32, ptr %1
	ret %Nat32 %2
}

define %Nat32 @queue_size(ptr %q) {
	%1 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 1
	%2 = load %Nat32, ptr %1
	ret %Nat32 %2
}

define zeroext %Bool @queue_isEmpty(ptr %q) {
	%1 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 1
	%2 = load %Nat32, ptr %1
	%3 = icmp eq %Nat32 %2, 0
	ret %Bool %3
}

define zeroext %Bool @queue_isFull(ptr %q) {
	%1 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 1
	%2 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	%3 = load %Nat32, ptr %1
	%4 = load %Nat32, ptr %2
	%5 = icmp eq %Nat32 %3, %4
	ret %Bool %5
}

define %Nat32 @queue_getPutPosition(ptr %q) {
	%1 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 2
	%pos = load %Nat32, ptr %1
	%2 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 2
	%3 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	%4 = load %Nat32, ptr %3
	%5 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 2
	%6 = load %Nat32, ptr %5
	%7 = call %Nat32 @next(%Nat32 %4, %Nat32 %6)
	store %Nat32 %7, ptr %2
; if_0
	%8 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 1
	%9 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	%10 = load %Nat32, ptr %8
	%11 = load %Nat32, ptr %9
	%12 = icmp ult %Nat32 %10, %11
	br %Bool %12, label %13, label %17
13:
	; then_0
	%14 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 1
	%15 = load %Nat32, ptr %14
	%16 = add %Nat32 %15, 1
	store %Nat32 %16, ptr %14
	br label %17
17:
	; endif_0
	ret %Nat32 %pos
}

define %Nat32 @queue_getGetPosition(ptr %q) {
	%1 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 3
	%pos = load %Nat32, ptr %1
	%2 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 3
	%3 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 0
	%4 = load %Nat32, ptr %3
	%5 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 3
	%6 = load %Nat32, ptr %5
	%7 = call %Nat32 @next(%Nat32 %4, %Nat32 %6)
	store %Nat32 %7, ptr %2
; if_0
	%8 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 1
	%9 = load %Nat32, ptr %8
	%10 = icmp ugt %Nat32 %9, 0
	br %Bool %10, label %11, label %15
11:
	; then_0
	%12 = getelementptr %queue_Queue, ptr %q, %Int32 0, %Int32 1
	%13 = load %Nat32, ptr %12
	%14 = sub %Nat32 %13, 1
	store %Nat32 %14, ptr %12
	br label %15
15:
	; endif_0
	ret %Nat32 %pos
}

define internal %Nat32 @next(%Nat32 %capacity, %Nat32 %x) {
; if_0
	%1 = add %Nat32 %x, 1
	%2 = icmp ult %Nat32 %1, %capacity
	br %Bool %2, label %3, label %6
3:
	; then_0
	%4 = add %Nat32 %x, 1
	ret %Nat32 %4
5:
	br label %6
6:
	; endif_0
	ret %Nat32 0
}
